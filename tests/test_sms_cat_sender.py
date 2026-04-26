import unittest

from sms_cat_sender import encode_ucs2_hex, normalize_phone_number, SmsCatSender


class FakeSerial:
    def __init__(self, responses):
        self._responses = [chunk for chunk in responses]
        self._active = b""
        self.writes = []
        self.timeout = 1

    def write(self, data):
        self.writes.append(data)
        if not self._active and self._responses:
            self._active = self._responses.pop(0)
        return len(data)

    @property
    def in_waiting(self):
        return len(self._active)

    def read(self, size=1):
        if not self._active:
            return b""
        chunk = self._active[:size]
        self._active = self._active[size:]
        return chunk


class SmsCatSenderTests(unittest.TestCase):
    def test_encode_ucs2_hex_for_chinese_text(self):
        self.assertEqual(
            encode_ucs2_hex("ABC123银尔达欢迎你"),
            "00410042004300310032003394F65C148FBE6B228FCE4F60",
        )

    def test_normalize_phone_number_keeps_digits_and_plus86(self):
        self.assertEqual(normalize_phone_number("+86 178-2687-9931"), "8617826879931")
        self.assertEqual(normalize_phone_number("17826879931"), "17826879931")

    def test_sender_writes_expected_text_mode_command_sequence(self):
        fake_serial = FakeSerial(
            [
                b"AT\r\nOK\r\n",
                b"ATE0\r\nOK\r\n",
                b"+ICCID:89861124201090117734\r\nOK\r\n",
                b"+CGATT: 1\r\nOK\r\n",
                b"+CSMS: 1,1,1\r\nOK\r\n",
                b"OK\r\n",
                b"OK\r\n",
                b"> ",
                b"+CMGS: 0\r\nOK\r\n",
            ]
        )
        sender = SmsCatSender(fake_serial, sleep_func=lambda _: None)

        result = sender.send_sms("17826879931", "ABC123银尔达欢迎你")

        self.assertTrue(result.success)
        self.assertEqual(result.iccid, "89861124201090117734")
        self.assertEqual(
            fake_serial.writes,
            [
                b"AT\r",
                b"ATE0\r",
                b"AT+ICCID\r",
                b"AT+CGATT?\r",
                b"AT+CSMS=1\r",
                b"AT+CMGF=1\r",
                b"AT+CSMP=17,167,0,8\r",
                b'AT+CMGS="17826879931"\r',
                b"00410042004300310032003394F65C148FBE6B228FCE4F60",
                b"\x1a",
            ],
        )


if __name__ == "__main__":
    unittest.main()
