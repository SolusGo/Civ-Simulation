import unittest
from engine.v4.simulation import Game,load,DEFAULT_ROSTER,DEFAULT_CONFIG
from engine.v4 import fidelity_wave2 as w

def yields():
    return dict(food=0.,production=0.,science=0.,culture=0.,gold=0.,faith=0.)

class Wave2Tests(unittest.TestCase):
    def game(self,key):
        roster=[p for p in load(DEFAULT_ROSTER) if p["ability"] in (key,"qu")]
        g=Game(roster,load(DEFAULT_CONFIG),42)
        return g,next(c for c in g.civs if c.ability==key)
    def test_luna_refund_and_cost(self):
        g,c=self.game("luna");q=c.capital()
        self.assertEqual(w.order_cost(c,q,"library",40),34)
        self.assertEqual(w.order_cost(c,q,"settler",80),72)
        w.on_complete(g,c,q,"library",34,True);self.assertEqual(q.production,3)
        w.on_complete(g,c,q,"settler",72,False);self.assertEqual(q.production,3)
    def test_terra_modes_replace_and_expire(self):
        g,c=self.game("terra");q=c.capital();g.turn=10
        w.on_complete(g,c,q,"library",40,True)
        y=yields();y["science"]=10;w.percent(g,c,q,y);self.assertAlmostEqual(y["science"],11)
        g.turn=12;w.on_complete(g,c,q,"market",40,True)
        y["science"]=10;y["gold"]=10;w.percent(g,c,q,y)
        self.assertEqual(y["science"],10);self.assertAlmostEqual(y["gold"],11)
        g.turn=22;y["gold"]=10;w.percent(g,c,q,y);self.assertEqual(y["gold"],10)
    def test_sol_continuous_build(self):
        g,c=self.game("sol");q=c.capital();q.state["queue_turns"]=3
        w.on_complete(g,c,q,"library",100,True);self.assertEqual(c.research,0)
        q.state["queue_turns"]=10;w.on_complete(g,c,q,"library",100,True)
        self.assertEqual(c.state["deliberation_science"],24)
        self.assertAlmostEqual(c.research,.84)
    def test_prayer_order_and_grace(self):
        g,c=self.game("children")
        for t in range(1,92,15):g.turn=t;w.tick(g,c)
        self.assertEqual(c.state["prayer_stage"],0);self.assertEqual(c.state["grace"],1)
        g.turn=92;w.tick(g,c);self.assertEqual(c.state["prayer_stage"],0)
    def test_cat_cap_and_uniqueness(self):
        g,c=self.game("cats");c.research=100;g.turn=1;w.tick(g,c)
        self.assertEqual(len(c.state["cat_homes"]),3)
        self.assertEqual(len(set(c.state["cat_homes"])),3)
    def test_bell_consumes_quietude(self):
        g,c=self.game("bell")
        for t in range(1,16):g.turn=t;w.tick(g,c)
        self.assertEqual(c.state["quietude"],3)
        enemy=next(o for o in g.civs if o.id!=c.id)
        g.wars[tuple(sorted((c.id,enemy.id))) ]={"start":16}
        g.turn=16;w.tick(g,c)
        self.assertEqual(c.state["quietude"],0);self.assertEqual(c.state["toll"],3)
        g.turn=21;w.tick(g,c);self.assertEqual(c.state["toll"],0)
    def test_drafts_once_per_class(self):
        g,c=self.game("drafts");q=c.capital();before=c.gold
        w.on_complete(g,c,q,"library",40,True);w.on_complete(g,c,q,"library",40,True)
        self.assertEqual(c.gold-before,60)
    def test_momentum_cap_and_decay(self):
        g,c=self.game("triumph");g.turn=2;w.victory(g,c,kills=20)
        self.assertEqual(c.state["momentum"],6)
        g.turn=3;w.tick(g,c);self.assertEqual(c.state["momentum"],6)
        g.turn=4;w.tick(g,c);self.assertEqual(c.state["momentum"],5)
    def test_colony_timer(self):
        g,c=self.game("colony")
        for t in range(1,91):g.turn=t;w.tick(g,c)
        self.assertEqual(c.capital().state["nodes"],1)
    def test_twelfth_chime(self):
        g,c=self.game("twelfth");q=c.capital()
        g.turn=6;y=yields();y["production"]=10;y["science"]=10
        w.percent(g,c,q,y);self.assertEqual(y["production"],17.5);self.assertEqual(y["science"],15)
        g.turn=7;y=yields();y["production"]=10;w.percent(g,c,q,y);self.assertEqual(y["production"],10)
    def test_commission_once(self):
        g,c=self.game("werribee");q=c.capital();before=c.gold
        w.on_complete(g,c,q,"library",40,True);w.on_complete(g,c,q,"library",40,True)
        self.assertEqual(c.gold-before,8)
if __name__=="__main__":unittest.main()
