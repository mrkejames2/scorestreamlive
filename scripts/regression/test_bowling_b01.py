import unittest
from app.services.bowling_scoring_service import score
class Scoring(unittest.TestCase):
    def test_totals(self):
        for rolls,total in [([10]*12,300),([10]*11+[9],299),([9,1]*10+[9],190),([5,5]*10+[5],150),([9,0]*10,90),([0]*20,0)]:
            with self.subTest(total=total):
                s=score(rolls); self.assertEqual(s['total'],total); self.assertTrue(s['complete'])
    def test_bonus(self):
        self.assertEqual(score([10,3,4])['frames'][0]['score'],17)
        self.assertEqual(score([3,7,7])['frames'][0]['score'],17)
        self.assertIsNone(score([10])['frames'][0]['score'])
    def test_invalid(self):
        for rolls in [[8,3],[10]*13,[0]*18+[10,7,4],[0]*18+[3,4,1],[-1],[True]]:
            with self.assertRaises(ValueError): score(rolls)
    def test_partial(self):
        self.assertEqual(score([0]*18+[10,7])['available_pins'],3)
        self.assertEqual(score([10,3])['available_pins'],7)
        self.assertEqual(score([])['current_frame'],1)
        self.assertEqual(score([3,4])['current_frame'],2)
if __name__=='__main__': unittest.main()
