import base64
import json
import os
import re
import secrets
import string
import time
from datetime import datetime
from pathlib import Path

import requests
from loguru import logger

DEFAULT_BARK_SERVER = 'https://api.day.app'
BARK_IV_ALPHABET = string.ascii_letters + string.digits
BARK_ALGO_PATTERN = re.compile(r'^AES(128|192|256)(CBC|ECB|GCM)(PKCS7)?$')
# Bark 客户端按算法校验密钥长度（AES192 为 24 字节），GCM 的 nonce 固定 12 字节
BARK_KEY_LENGTH = {128: 16, 192: 24, 256: 32}
BARK_IV_LENGTH = {'CBC': 16, 'GCM': 12}


class CookieIssueNotifier:
    def __init__(self, session, state_path=None, cooldown_seconds=None):
        self.session = session
        self.wecom_webhook = os.getenv('WECOM_BOT_WEBHOOK', '').strip()
        self.bark_key = os.getenv('BARK_KEY', '').strip()
        self.bark_server = (os.getenv('BARK_SERVER') or '').strip() or DEFAULT_BARK_SERVER
        self.bark_group = os.getenv('BARK_GROUP', '').strip()
        self.bark_crypt_algo = os.getenv('BARK_CRYPT_ALGO', '').strip()
        self.bark_crypt_key = os.getenv('BARK_CRYPT_KEY', '').strip()
        self.generic_webhook = os.getenv('GENERIC_WEBHOOK_URL', '').strip()
        self.timeout = 10

        if cooldown_seconds is None:
            try:
                cooldown_seconds = int(os.getenv('NOTIFY_COOLDOWN_SECONDS', '3600'))
            except ValueError:
                cooldown_seconds = 3600
        self.cooldown_seconds = max(0, cooldown_seconds)
        self.state_path = Path(
            state_path or os.getenv('NOTIFY_STATE_FILE', 'data/notification_state.json')
        )

    def notify(self, title, reason, action, detail=''):
        channels = [
            name for name, enabled in (
                ('企业微信', self.wecom_webhook),
                ('Bark', self.bark_key),
                ('通用 Webhook', self.generic_webhook),
            ) if enabled
        ]
        if not channels or not self._should_notify():
            return

        account = self.session.cookies.get('unb', '') or '未知'
        occurred_at = datetime.now().astimezone().strftime('%Y-%m-%d %H:%M:%S %Z')
        lines = [
            f'账号：{account}',
            f'原因：{reason}',
            f'时间：{occurred_at}',
            f'处理建议：{action}',
        ]
        if detail:
            lines.append(f'错误详情：{detail[:500]}')
        body = '\n'.join(lines)
        message = f'{title}\n{body}'

        sent_any = False
        for channel in channels:
            try:
                if channel == '企业微信':
                    self._send_wecom(message)
                elif channel == 'Bark':
                    self._send_bark(title, body)
                else:
                    self._send_generic(title, message)
                sent_any = True
                logger.info(f'{channel}通知发送成功')
            except Exception as exc:
                logger.error(f'{channel}通知发送失败：{type(exc).__name__}')

        if sent_any and self.cooldown_seconds > 0:
            self._mark_notified()

    def reset(self):
        try:
            if not self.state_path.exists():
                return
            self.state_path.write_text('{}', encoding='utf-8')
        except OSError as exc:
            logger.warning(f'清理通知状态失败：{type(exc).__name__}')

    def _should_notify(self):
        if self.cooldown_seconds == 0:
            return True
        try:
            state = json.loads(self.state_path.read_text(encoding='utf-8'))
            if not isinstance(state, dict):
                return True
            last_sent = float(state.get('last_sent', 0))
            return time.time() - last_sent >= self.cooldown_seconds
        except FileNotFoundError:
            return True
        except (OSError, ValueError, TypeError, json.JSONDecodeError):
            return True

    def _mark_notified(self):
        try:
            self.state_path.parent.mkdir(parents=True, exist_ok=True)
            temp_path = self.state_path.with_name(f'{self.state_path.name}.tmp')
            temp_path.write_text(
                json.dumps({'last_sent': time.time()}), encoding='utf-8'
            )
            temp_path.replace(self.state_path)
        except OSError as exc:
            logger.warning(f'保存通知状态失败：{type(exc).__name__}')

    def _send_wecom(self, message):
        response = requests.post(
            self.wecom_webhook,
            json={'msgtype': 'text', 'text': {'content': message}},
            timeout=self.timeout,
        )
        response.raise_for_status()
        result = response.json()
        if result.get('errcode') != 0:
            raise RuntimeError(f'企业微信返回错误码 {result.get("errcode")}')

    def _send_bark(self, title, message):
        push_url = f'{self.bark_server.rstrip("/")}/push'
        payload = {
            'title': title,
            'body': message,
        }
        if self.bark_group:
            payload['group'] = self.bark_group

        cipher_spec = self._bark_cipher_spec()
        if cipher_spec is None:
            payload['device_key'] = self.bark_key
            response = requests.post(push_url, json=payload, timeout=self.timeout)
        else:
            # 密文含 + / 等字符，改用表单提交由 requests 负责 URL 编码
            ciphertext, iv = self._encrypt_bark_payload(payload, cipher_spec)
            data = {'device_key': self.bark_key, 'ciphertext': ciphertext}
            if iv:
                data['iv'] = iv
            response = requests.post(push_url, data=data, timeout=self.timeout)

        response.raise_for_status()
        result = response.json()
        if result.get('code') != 200:
            raise RuntimeError(f'Bark 返回错误码 {result.get("code")}')

    def _bark_cipher_spec(self):
        """返回 (密钥位数, 模式)；BARK_CRYPT_ALGO 为 None 或空时返回 None 表示不加密。"""
        normalized = re.sub(r'[^A-Za-z0-9]', '', self.bark_crypt_algo).upper()
        if normalized in ('', 'NONE'):
            return None
        if normalized.endswith('NOPADDING'):
            raise ValueError('Bark 推送加密仅支持 pkcs7 填充，请在 App 加密设置中改为 pkcs7')
        match = BARK_ALGO_PATTERN.match(normalized)
        if not match:
            raise ValueError(f'不支持的 Bark 加密算法：{self.bark_crypt_algo}（示例：AES128/CBC/PKCS7）')
        bits = int(match.group(1))
        key_length = BARK_KEY_LENGTH[bits]
        if not self.bark_crypt_key:
            raise ValueError('已设置 BARK_CRYPT_ALGO，但 BARK_CRYPT_KEY 为空')
        if len(self.bark_crypt_key) != key_length or not self.bark_crypt_key.isascii():
            raise ValueError(
                f'BARK_CRYPT_KEY 需为 {key_length} 个 ASCII 字符，且与 Bark App 中的密钥一致'
            )
        return bits, match.group(2)

    def _encrypt_bark_payload(self, payload, cipher_spec):
        from Crypto.Cipher import AES
        from Crypto.Util.Padding import pad

        _, mode = cipher_spec
        key = self.bark_crypt_key.encode('ascii')
        plaintext = pad(json.dumps(payload, ensure_ascii=False).encode('utf-8'), AES.block_size)
        iv = ''.join(
            secrets.choice(BARK_IV_ALPHABET)
            for _ in range(BARK_IV_LENGTH.get(mode, 0))
        )
        iv_bytes = iv.encode('ascii')

        if mode == 'CBC':
            ciphertext = AES.new(key, AES.MODE_CBC, iv_bytes).encrypt(plaintext)
        elif mode == 'ECB':
            ciphertext = AES.new(key, AES.MODE_ECB).encrypt(plaintext)
        else:
            cipher = AES.new(key, AES.MODE_GCM, nonce=iv_bytes)
            ciphertext, tag = cipher.encrypt_and_digest(plaintext)
            ciphertext += tag

        return base64.b64encode(ciphertext).decode('ascii'), iv

    def _send_generic(self, title, message):
        response = requests.post(
            self.generic_webhook,
            json={'title': title, 'content': message},
            timeout=self.timeout,
        )
        response.raise_for_status()
