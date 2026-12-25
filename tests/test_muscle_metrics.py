"""Synthetic movement and safety checks. No original recordings or names needed."""
import sys
from pathlib import Path
import unittest
import numpy as np

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from muscle_metrics import RULES, components, evaluate, ramp, stable_run
from muscle_review import review, profile


def example():
    # Three controlled cycles. The nominal and perturbed solutions are identical.
    n=103
    t=np.arange(n)
    q=(1+np.cos((t-6)*2*np.pi/30))/2
    bar=np.zeros((5,n,5))
    bar[:,:,1]=.7+.4*q
    arm=np.zeros((5,n,6,3))
    for side,h in enumerate((-1,1)):
        arm[:,:,side]=[h*.16,.5,0.]
        arm[:,:,2+side,0]=h*(.42-.2*q)
        arm[:,:,2+side,1]=.45+.35*q
        arm[:,:,2+side,2]=-.13+.10*q
        arm[:,:,4+side,0]=h*.42
        arm[:,:,4+side,1]=bar[:,:,1]
        arm[:,:,4+side,2]=-.13+.10*q
    meta={'n':n,'range':[[6,21,36],[36,51,66],[66,81,96]],'warn':[],'t0':0.}
    return meta,bar,arm,np.zeros((n,2))


class TestKinematics(unittest.TestCase):
    def test_symmetric_repeatable_movement(self):
        rs,frames=evaluate(*example())
        self.assertEqual([x['score'] for x in rs],[100]*3)
        self.assertEqual(sum(x.weight for x in RULES),100)
        self.assertTrue((frames['state'][:6]==0).all())
        self.assertTrue((frames['state'][6:97]==1).all())
        self.assertTrue((frames['state'][97:]==0).all())
        self.assertTrue(np.allclose(frames['moments'][...,0],frames['moments'][...,1]))
        for q in RULES:
            self.assertEqual(ramp(q.good,q),1)
            self.assertEqual(ramp(q.poor,q),0)
            self.assertLessEqual(ramp(q.signal,q),1)

    def test_per_kg_moment_and_translation_invariance(self):
        _,_,poses,_=example()
        part=poses[0,21:22]
        result=components(part)
        np.testing.assert_allclose(result[0,0],(.42-.16)*9.80665/2)
        np.testing.assert_allclose(result[0,1],.13*9.80665/2)
        np.testing.assert_allclose(result[0,2],0)
        np.testing.assert_allclose(components(part+[.27,-.3,.1]),result)
        self.assertFalse(np.allclose(result,components(part,.15)))

    def test_single_spike_cannot_create_red_window(self):
        np.testing.assert_array_equal(stable_run([1,1,0,1,1,1,1,1,0,1]),[0,0,0,1,1,1,1,1,0,0])
        meta,bar,x,pts=example()
        bar[:,51,3]=.2
        rs,d=evaluate(meta,bar,x,pts)
        self.assertFalse(rs[1]['events'])
        self.assertFalse(np.any(d['state']==2))

    def test_landing_deviation_is_local_and_consensus_based(self):
        meta,bar,x,pts=example()
        bar[:,47:56,2]=-.10
        rs,d=evaluate(meta,bar,x,pts)
        self.assertEqual([r['score'] for r in rs],[100,80,100])
        self.assertEqual(rs[1]['events'][0]['key'],'land')
        self.assertTrue((d['state'][51,:2]==2).all())
        self.assertTrue((d['state'][51,2]==1).all())
        self.assertTrue((d['state'][81]==1).all())
        bar[2,47:56,2]=.10
        rs,d=evaluate(meta,bar,x,pts)
        self.assertFalse(rs[1]['events'])
        self.assertTrue(rs[1]['quality'][2]['borderline'])
        self.assertFalse(np.any(d['state']==2))

    def test_occlusion_and_possible_assistance_do_not_penalize_athlete(self):
        meta,bar,x,pts=example()
        meta['warn']=[[49/30,53/30,'有人靠近保护，机位遮挡']]
        bar[:,47:56,2]=-.095
        rs,d=evaluate(meta,bar,x,pts)
        self.assertTrue(rs[1]['aided'])
        self.assertFalse(rs[1]['quality'][0]['eligible'])
        self.assertFalse(rs[1]['quality'][2]['eligible'])
        self.assertLess(rs[1]['weight'],100)
        self.assertTrue(np.all(d['state'][49:54]==0))
        self.assertTrue(np.all(d['moments'][:,49:54]==-1))
        self.assertEqual(rs[1]['score'],100)
        people=[('a1',r) for r in rs]
        for _,r in people:review(r,people)
        self.assertEqual(profile(people)['count'],2)

    def test_no_score_if_all_components_are_unobservable(self):
        meta,bar,x,pts=example()
        meta['warn']=[[45/30,68/30,'有人靠近保护，机位遮挡']]
        with self.assertRaisesRegex(ValueError, '可用指标不足'):
            evaluate(meta,bar,x,pts)

    def test_tilt_uncertainty_keeps_landing(self):
        meta,bar,x,pts=example()
        meta['warn']=[[44/30,60/30,'杆端不清，杠铃倾角不确定']]
        bar[:,45:58,3]=.12
        bar[:,47:56,2]=.11
        rs,d=evaluate(meta,bar,x,pts)
        self.assertFalse(rs[1]['quality'][3]['eligible'])
        self.assertTrue(rs[1]['quality'][2]['alert'])
        self.assertTrue(d['badTilt'][51])
        self.assertFalse(d['blocked'][51])
        self.assertEqual(rs[1]['weight'],85)

    def test_sensitivity_prevents_single_fit_alert(self):
        meta,bar,x,pts=example()
        x[0,44:58,2,0]-=.10
        rs,d=evaluate(meta,bar,x,pts)
        self.assertTrue(rs[1]['quality'][1]['borderline'])
        self.assertFalse(np.any(d['state']==2))
        self.assertEqual(d['state'][51,2,0],0)
        self.assertEqual(d['state'][51,2,1],1)

    def test_invalid_samples_stop_output(self):
        meta,bar,x,pts=example()
        x[4,10,2,0]=float('nan')
        with self.assertRaises(ValueError): evaluate(meta,bar,x,pts)
        meta,bar,x,pts=example()
        meta['range'][1][0]+=1
        with self.assertRaises(ValueError): evaluate(meta,bar,x,pts)


if __name__=='__main__':
    unittest.main()
