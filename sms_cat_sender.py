from __future__ import annotations

import argparse
import re
import sys
import time
from dataclasses import dataclass
from typing import Callable, Optional

try:
    import serial  # type: ignore
except ImportError:  # pragma: no cover - handled at runtime for CLI usage
    serial = None


def normalize_phone_number(phone_number: str) -> str:
    digits = re.sub(r"\D", "", phone_number)
    if not digits:
        raise ValueError("手机号不能为空")
    return digits


def encode_ucs2_hex(text: str) -> str:
    return text.encode("utf-16-be").hex().upper()


@dataclass
class SendResult:
    success: bool
    iccid: Optional[str]
    payload_hex: str
    final_response: str


class SmsCatSender:
    def __init__(self, serial_port, sleep_func: Callable[[float], None] = time.sleep):
        self.serial = serial_port
        self.sleep = sleep_func

    def _read_available(self) -> bytes:
        data = b""
        while getattr(self.serial, "in_waiting", 0):
            waiting = max(int(getattr(self.serial, "in_waiting", 0)), 1)
            data += self.serial.read(waiting)
            self.sleep(0.02)
        return data

    def flush_boot_logs(self, settle_seconds: float = 0.5) -> str:
        self.sleep(settle_seconds)
        return self._read_available().decode("ascii", errors="replace")

    def send_command(self, command: str, wait_seconds: float = 0.5) -> str:
        self.serial.write(command.encode("ascii") + b"\r")
        self.sleep(wait_seconds)
        return self._read_available().decode("ascii", errors="replace")

    def wait_for_prompt(self, timeout_seconds: float = 5.0) -> str:
        deadline = time.monotonic() + timeout_seconds
        data = b""
        while time.monotonic() < deadline:
            if getattr(self.serial, "in_waiting", 0):
                waiting = max(int(getattr(self.serial, "in_waiting", 0)), 1)
                chunk = self.serial.read(waiting)
                data += chunk
                if b">" in data:
                    break
            else:
                self.sleep(0.05)
        prompt = data.decode("ascii", errors="replace")
        if ">" not in prompt:
            raise RuntimeError(f"模块没有返回短信输入提示符: {prompt!r}")
        return prompt

    def _extract_iccid(self, response: str) -> Optional[str]:
        match = re.search(r"\+ICCID\s*:?\s*([0-9]{10,22})", response)
        return match.group(1) if match else None

    def _is_attached(self, response: str) -> bool:
        return bool(re.search(r"\+C[G]?ATT\s*:?\s*1\b", response))

    def send_sms(self, phone_number: str, text: str) -> SendResult:
        payload_hex = encode_ucs2_hex(text)
        target = normalize_phone_number(phone_number)

        at_response = self.send_command("AT")
        if "OK" not in at_response:
            raise RuntimeError(f"AT握手失败: {at_response!r}")

        echo_response = self.send_command("ATE0")
        if "OK" not in echo_response:
            raise RuntimeError(f"关闭回显失败: {echo_response!r}")

        iccid_response = self.send_command("AT+ICCID")
        iccid = self._extract_iccid(iccid_response)
        if not iccid or "OK" not in iccid_response:
            raise RuntimeError(f"读取ICCID失败: {iccid_response!r}")

        attach_response = self.send_command("AT+CGATT?", wait_seconds=1.0)
        if not self._is_attached(attach_response):
            raise RuntimeError(f"模块未附着网络: {attach_response!r}")

        for command in ("AT+CSMS=1", "AT+CMGF=1", "AT+CSMP=17,167,0,8"):
            response = self.send_command(command)
            if "OK" not in response:
                raise RuntimeError(f"执行命令失败 {command}: {response!r}")

        self.serial.write(f'AT+CMGS="{target}"'.encode("ascii") + b"\r")
        self.wait_for_prompt()
        self.serial.write(payload_hex.encode("ascii"))
        self.serial.write(b"\x1A")
        self.sleep(3.0)
        final_response = self._read_available().decode("ascii", errors="replace")
        success = "+CMGS:" in final_response and "OK" in final_response
        if not success:
            raise RuntimeError(f"短信发送失败: {final_response!r}")
        return SendResult(success=success, iccid=iccid, payload_hex=payload_hex, final_response=final_response)


def build_arg_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="短信猫中文短信发送脚本（参考银尔达 Air724/Air780 TEXT+UCS2 流程）")
    parser.add_argument("--port", required=True, help="串口号，例如 COM3 或 /dev/ttyUSB0")
    parser.add_argument("--baudrate", type=int, default=115200, help="波特率，默认 115200")
    parser.add_argument("--phone", required=True, help="目标手机号，例如 13800138000")
    parser.add_argument("--text", required=True, help="短信内容，支持中文")
    parser.add_argument("--timeout", type=float, default=1.0, help="串口超时秒数，默认 1.0")
    return parser


def main() -> int:
    parser = build_arg_parser()
    args = parser.parse_args()

    if serial is None:
        print("缺少 pyserial，请先执行: pip install pyserial", file=sys.stderr)
        return 2

    try:
        with serial.Serial(args.port, args.baudrate, timeout=args.timeout) as ser:
            sender = SmsCatSender(ser)
            boot_logs = sender.flush_boot_logs()
            if boot_logs.strip():
                print("[INFO] 已忽略开机日志:")
                print(boot_logs.strip())

            result = sender.send_sms(args.phone, args.text)
            print("[OK] 短信发送成功")
            print(f"[OK] ICCID: {result.iccid}")
            print(f"[OK] UCS2 HEX: {result.payload_hex}")
            print(f"[OK] 模块响应: {result.final_response.strip()}")
            return 0
    except Exception as exc:
        print(f"[ERROR] {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
