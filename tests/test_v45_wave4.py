import unittest
from engine.v4.simulation import Game,load,DEFAULT_ROSTER,DEFAULT_CONFIG
from engine.v4 import fidelity_wave4 as w

def yields():
    return dict(food=10.,production=10.,science=10.,culture=10.,gold=10.,faith=10.)

class Wave4Tests(unittest.TestCase):
    def game(self,key):
        roster=[p for p in load(DEFAULT_ROSTER) if p["ability"] in (key,"qu")]
        g=Game(roster,load(DEFAULT_CONFIG),42)
        return g,next(c for c in g.civs if c.ability==key)
    def test_reinvention_cap(self):
        g,c=self.game("relentless");u=c.army[0]
        for _ in range(5):w.upgrade(c,u)
        self.assertEqual(u.state["reinvention"],3)
        c.state["chapter"]=6;w.upgrade(c,u);self.assertEqual(u.state["reinvention"],4)
    def test_reconstruction_preserves_veteran(self):
        g,c=self.game("rouls");u=c.army[0];u.xp=41;u.hp=0;c.army.remove(u)
        c.state["anima"]=2;g.turn=10;w.reconstruct(g,c,[u])
        self.assertEqual((u.hp,u.xp,u.immobilized_until),(50,41,11))
        self.assertEqual(c.state["anima"],1)
        w.reconstruct(g,c,[u]);self.assertEqual(c.army.count(u),1)
        self.assertEqual(c.state["anima"],1)
    def test_anima_cap(self):
        g,c=self.game("rouls");w.anima(c,20);self.assertEqual(c.state["anima"],5)
        c.capital().buildings.add("choir");w.anima(c,20);self.assertEqual(c.state["anima"],7)
    def test_beta_target_and_send(self):
        g,c=self.game("capano");b=next(x for x in g.civs if x.id!=c.id)
        u,v=c.army[0],b.army[0];v.strength=u.strength+1
        for _ in range(4):w.after_battle(g,c,[u],[v],[],True)
        self.assertEqual(u.state["beta"]["count"],4)
        self.assertAlmostEqual(w.unit_factor(g,c,u,True,b.capital(),[v],[u]),1.2)
        u.hp=50;w.after_battle(g,c,[u],[v],[v],True)
        self.assertEqual((u.hp,c.state["sends"]),(75,1));self.assertNotIn("beta",u.state)
    def test_zeal_training(self):
        g,c=self.game("dual");q=c.capital();u=c.army[0]
        q.buildings.add("barracks");w.on_train(g,c,q,u);self.assertNotIn("zeal",u.promotions)
        q.buildings.add("temple");w.on_train(g,c,q,u);self.assertIn("zeal",u.promotions)
    def test_joy_burst(self):
        g,c=self.game("sky");g.turn=10;w.joy(g,c,100)
        self.assertEqual(c.state["beyond_until"],16)
        w.joy(g,c,30);self.assertEqual(c.state["joy"],100)
        g.turn=16;w.tick(g,c);self.assertEqual(c.state["joy"],25)
    def test_memory_once(self):
        g,c=self.game("firstnight");w.memory(c,"night",5,5);r=c.research
        w.memory(c,"night",5,5);self.assertEqual(c.research,r)
        c.research=14;w.tick(g,c);self.assertGreater(c.research,14)
    def test_provisions_housing(self):
        g,c=self.game("lastcity");q=c.capital();q.buildings.add("granary");g.turn=1
        w.lastcity_tick(g,c)
        self.assertEqual(c.state["housing"],18)
        self.assertGreater(c.state["provisions"],45)
        q.population=30;c.state["provisions"]=0;g.turn=16;w.lastcity_tick(g,c)
        self.assertGreaterEqual(c.state["provisions"],0)
        self.assertLess(c.state["morale"],65)
    def test_kingdoms_houses(self):
        g,c=self.game("kingdoms");q=c.capital();g.turn=1;w.government_tick(g,c)
        self.assertEqual(len(q.state["houses"]),2)
        q.buildings.add("walls");w.government_tick(g,c);self.assertEqual(q.state["stability"],75)
    def test_authority_capture_unique(self):
        g,c=self.game("shattered");b=next(x for x in g.civs if x.id!=c.id)
        w.capture(g,c,b.capital(),b.id);self.assertEqual(c.state["authority"],86)
        w.capture(g,c,b.capital(),b.id);self.assertEqual(c.state["authority"],86)
    def test_paradise_magic_once_per_era(self):
        g,c=self.game("paradise");c.state["dreams"]=12;g.turn=10;w.tick(g,c)
        self.assertEqual(c.state["dreams"],6);self.assertEqual(c.capital().state["magic_until"],34)
        g.turn=35;w.tick(g,c);self.assertEqual(c.state["dreams"],6)
    def test_legacy_formation(self):
        g,c=self.game("messi");u=c.army[0];q=c.capital()
        self.assertAlmostEqual(w.unit_factor(g,c,u,True,q,[],[u,u,u]),1.05)
        c.state["chapter"]=3;self.assertAlmostEqual(w.unit_factor(g,c,u,True,q,[],[u,u,u]),1.08)
if __name__=="__main__":unittest.main()
