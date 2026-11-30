import unittest
from engine.v4.simulation import Game,load,DEFAULT_CONFIG,DEFAULT_ROSTER
from engine.v4.victories import capital_target, vote_target, domination_eligible
from engine.v4.abilities import CITY_RULES, tick, on_battle, city_yields, RESTRICT_FOUND
from analytics.v4_monte_carlo import summarize,wilson

class V4Tests(unittest.TestCase):
    def setUp(self):
        self.roster=load(DEFAULT_ROSTER);self.cfg=load(DEFAULT_CONFIG)
    def game(self,*keys):
        profiles=[p for p in self.roster if p["ability"] in keys]
        return Game(profiles,{**self.cfg,"max_turn":5},42)
    def test_roster_coverage(self):
        self.assertEqual(len(self.roster),87)
        self.assertEqual({p["ability"] for p in self.roster},set(CITY_RULES))
        self.assertEqual(sum(p["collection"]=="Wacky III" for p in self.roster),26)
    def test_scaling(self):
        self.assertEqual(capital_target(87,self.cfg),25)
        self.assertEqual(capital_target(56,self.cfg),20)
        self.assertLess(capital_target(150,self.cfg),105)
        self.assertEqual(capital_target(2,self.cfg),2)
        self.assertEqual(vote_target(100,self.cfg),48)
    def test_land_placement(self):
        g=Game(self.roster,self.cfg,42)
        self.assertTrue(all(g.terrain[q.y][q.x]!="water" for q in g.cities))
        self.assertTrue(all(g.terrain[y][x]!="water" for x,y in g.citystates))
        self.assertTrue(any("water" in row for row in g.terrain))
    def test_determinism(self):
        cfg={**self.cfg,"max_turn":15,"snapshot_every":5}
        self.assertEqual(Game(self.roster[:6],cfg,7).run(),Game(self.roster[:6],cfg,7).run())
    def test_full_roster_smoke(self):
        r=Game(self.roster,{**self.cfg,"max_turn":5},1).run()
        self.assertEqual(len(r["final"]["standings"]),87)
        self.assertEqual(r["snapshots"][-1]["turn"],r["endturn"])
    def test_boundless_razes_and_credits_once(self):
        g=self.game("boundless","qu","t1");a=next(c for c in g.civs if c.ability=="boundless");b=next(c for c in g.civs if c.ability=="qu")
        self.assertFalse(g.found(a,a.cities[0]));q=b.cities[0];g.capture(a,b,q)
        self.assertTrue(q.destroyed);self.assertEqual(len(a.cities),1);self.assertEqual(g.credits()[a.id],2);g.check()
    def test_qu_biomass(self):
        g=self.game("qu","t1");q=next(c for c in g.civs if c.ability=="qu");other=next(c for c in g.civs if c!=q)
        on_battle(g,q,other,3);self.assertEqual(q.state["biomass"],3)
        on_battle(g,q,other,0);self.assertEqual(q.state["biomass"],3)
    def test_possession_conserves_formation(self):
        g=self.game("freehold","qu");a=next(c for c in g.civs if c.ability=="freehold");b=next(c for c in g.civs if c!=a)
        key=tuple(sorted((a.id,b.id)));g.wars[key]={};u=b.army[0];u.hp=50
        before=sum(len(c.army) for c in g.civs);tick(g,a)
        self.assertIn(u,a.army);self.assertNotIn(u,b.army);self.assertEqual(u.owner,a.id)
        g.turn=u.return_turn;g.recover(a);self.assertIn(u,b.army);self.assertEqual(sum(len(c.army) for c in g.civs),before);g.check()
    def test_household_recall(self):
        g=self.game("household","qu");a=next(c for c in g.civs if c.ability=="household");b=next(c for c in g.civs if c!=a)
        g.wars[tuple(sorted((a.id,b.id)))]={}
        for u in a.army:u.hp=20
        tick(g,a);self.assertTrue(all(u.hp==100 and u.immobilized_until==2 for u in a.army))
        self.assertEqual(a.state["recall_until"],20)
    def test_fleshborn_no_hammers(self):
        g=self.game("fleshborn","qu");a=next(c for c in g.civs if c.ability=="fleshborn")
        y=dict(food=2,production=10,gold=1,science=1,culture=1,faith=0)
        self.assertEqual(city_yields(g,a,a.cities[0],y)["production"],0)
    def test_borrowed_no_debt_advance(self):
        g=self.game("borrowed","qu");a=next(c for c in g.civs if c.ability=="borrowed");tick(g,a)
        self.assertNotIn("debt",a.state);self.assertEqual(a.research,0)
    def test_analytics(self):
        r=self.roster[:2];g=Game(r,{**self.cfg,"max_turn":5},1,record=False)
        s=summarize([g.run()],r);self.assertEqual(s["runs"],1);self.assertEqual(sum(s["victory_distribution"].values()),1)
        self.assertLessEqual(wilson(1,1)[0],1)
if __name__=="__main__":unittest.main()
