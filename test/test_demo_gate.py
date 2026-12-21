"""门禁演示专用临时用例：故意失败，验证"不绿拒 PR"。演示后立即删除。"""

import unittest


class GateDemoTest(unittest.TestCase):
    def test_intentional_failure_for_gate_demo(self):
        self.fail("门禁演示：此用例故意失败，验证 required checks 变红后 Merge 被锁")


if __name__ == "__main__":
    unittest.main()
