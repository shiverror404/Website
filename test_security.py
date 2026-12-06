import time, unittest
import security as s

class T(unittest.TestCase):
    def test_password_rules(self):
        for bad in ["", "short1!", "aaaaaaaaaaaaaaaa", "password12345", "Jarvis@123456", "admin1234567890"]:
            self.assertFalse(s.password_ok(bad), bad)
        self.assertTrue(s.password_ok("kT9#vQ2$mL8!xR4p"))
        self.assertTrue(s.password_ok("correct horse battery staple"))

    def test_same(self):
        self.assertTrue(s.same("abc", "abc"))
        self.assertFalse(s.same("abc", "abd"))
        self.assertFalse(s.same("abc", "abcd"))
        self.assertFalse(s.same(None, "x"))

    def test_token_roundtrip_and_tamper(self):
        k = s.derive_key("kT9#vQ2$mL8!xR4p")
        t = s.issue_token(k, "UA1")
        self.assertTrue(s.verify_token(k, t, "UA1"))
        self.assertIsNone(s.verify_token(k, t, "OtherBrowser"))          # UA bind
        self.assertIsNone(s.verify_token(k, t[:-2] + "xx", "UA1"))       # signature tamper
        p, sig = t.split(".")
        self.assertIsNone(s.verify_token(k, p + "A." + sig, "UA1"))      # payload tamper
        self.assertIsNone(s.verify_token(s.derive_key("another-secret-123456"), t, "UA1"))  # wrong key
        for junk in ["", "a", "a.b", "a.b.c", "x" * 500, None, "....", "e30.e30"]:
            self.assertIsNone(s.verify_token(k, junk, "UA1"))

    def test_token_expiry_and_revoke(self):
        k = s.derive_key("kT9#vQ2$mL8!xR4p")
        now = 1_000_000
        t = s.issue_token(k, "u", ttl=60, now=now)
        self.assertTrue(s.verify_token(k, t, "u", now=now + 59))
        self.assertIsNone(s.verify_token(k, t, "u", now=now + 61))
        jti = s.verify_token(k, t, "u", now=now)
        self.assertIsNone(s.verify_token(k, t, "u", revoked={jti}, now=now))

    def test_raw_password_is_not_a_token(self):
        k = s.derive_key("kT9#vQ2$mL8!xR4p")
        self.assertIsNone(s.verify_token(k, "kT9#vQ2$mL8!xR4p", ""))

    def test_totp_rfc6238_vector(self):
        sec = "GEZDGNBVGY3TQOJQGEZDGNBVGY3TQOJQ"  # RFC 6238: "12345678901234567890"
        self.assertEqual(s.totp_counter(sec, "287082", now=59), 1)
        self.assertEqual(s.totp_counter(sec, "081804", now=1111111109), 37037036)
        self.assertIsNone(s.totp_counter(sec, "000000", now=59))
        self.assertIsNone(s.totp_counter(sec, "28708", now=59))
        self.assertIsNone(s.totp_counter(sec, "abcdef", now=59))
        self.assertIsNone(s.totp_counter("not base32 !!", "287082", now=59))
        self.assertEqual(s.totp_counter(sec, "287082", now=59 + 30), 1)   # 1 step clock drift ok
        self.assertIsNone(s.totp_counter(sec, "287082", now=59 + 120))    # zyada purana nahi chalega
        self.assertEqual(len(s.new_totp_secret()), 32)

    def test_limiter(self):
        L = s.Limiter(3, 100)
        for i in range(3):
            self.assertEqual(L.wait("a", now=10 + i), 0); L.fail("a", now=10 + i)
        self.assertGreater(L.wait("a", now=13), 0)
        self.assertEqual(L.wait("b", now=13), 0)          # dusri key par asar nahi
        self.assertEqual(L.wait("a", now=10 + 101 + 2), 0)  # window nikalne ke baad khul gaya
        L.reset("a"); self.assertEqual(L.wait("a", now=13), 0)

    def test_limiter_memory_cap(self):
        L = s.Limiter(1, 100, max_keys=100)
        for i in range(1000): L.fail("k%d" % i, now=5)
        self.assertLessEqual(len(L._d), 100)

    def test_client_ip_cannot_be_spoofed(self):
        h = {"x-forwarded-for": "6.6.6.6, 1.2.3.4"}            # attacker ne 6.6.6.6 likha, proxy ne asli IP jodi
        self.assertEqual(s.client_ip(h, "10.0.0.1", 1), "1.2.3.4")
        self.assertEqual(s.client_ip({}, "10.0.0.1", 1), "10.0.0.1")
        self.assertEqual(s.client_ip(h, "10.0.0.1", 0), "10.0.0.1")

if __name__ == "__main__":
    unittest.main(verbosity=1)
