import unittest
from engine.v4.simulation import Game,load,DEFAULT_ROSTER,DEFAULT_CONFIG
from engine.v4 import fidelity_wave3 as w

class Wave3Tests(unittest.TestCase):
    def game(self,key):
        r=[p for p in load(DEFAULT_ROSTER) if p["ability"] in (key,"qu")]
        g=Game(r,load(DEFAULT_CONFIG),42)
        return g,next(c for c in g.civs if c.ability==key)
    def test_azul_refit_identity(self):
        g,c=self.game("azul");u=c.army[0]
        self.assertEqual(u.kind,"fighter")
        w.tick(g,c);self.assertEqual(sum(bool(z.state.get("player")) for z in c.army),1)
        old=u.id;u.hp=47;c.research=56;w.tick(g,c)
        self.assertEqual((u.id,u.hp,u.state["melee"],u.state["ranged"]),(old,47,16,37))
        self.assertEqual(w.hull_stats("testudon",7),(155,205,1875))
    def test_viltrum_scourge_once(self):
        g,c=self.game("viltrum");q=c.capital();q.population=20;q.buildings.add("academy")
        c.research=56;g.turn=100
        for _ in range(5):w.train(g,c,q,"viltrumite")
        normal=len([u for u in c.army if u.kind!="viltrumite"])
        w.scourge(g,c);self.assertEqual(c.state["scourge_outbreak"],124)
        g.turn=124;w.scourge(g,c)
        self.assertEqual(q.population,6)
        self.assertEqual(sum(u.kind=="viltrumite" for u in c.army),2)
        self.assertEqual(sum(u.kind!="viltrumite" for u in c.army),normal)
        self.assertTrue(all(u.hp==25 for u in c.army if u.kind=="viltrumite"))
        g.turn=125;w.scourge(g,c);self.assertEqual(q.population,6)
        g.turn=184;w.scourge(g,c);self.assertEqual(c.state["scourge_phase"],"recovery")
    def test_indigo_exclusive_rank(self):
        g,c=self.game("indigo");u=c.army[0]
        u.state["training"]=65;self.assertEqual(w.rank(u),3)
        w.indigo_tick(c);self.assertIn("partner",u.promotions)
        u.state["training"]=90;self.assertEqual(w.rank(u),4)
        self.assertLessEqual(sum("partner" in z.promotions for z in c.army),2)
    def test_context_cost_capacity_cache(self):
        g,c=self.game("token");c.state["tokens"]=3000;g.turn=1
        self.assertEqual(w.context_capacity(c),3000)
        self.assertTrue(w.token_spend(g,c,"test",250))
        self.assertEqual(c.state["tokens"],2250)
        self.assertTrue(w.token_spend(g,c,"test",250))
        self.assertEqual(c.state["tokens"],1687)
        self.assertEqual(c.state["saturation"],2)
        self.assertEqual(c.state["saturation_until"],10)
        before=c.state["tokens"]
        self.assertFalse(w.token_spend(g,c,"other",5000));self.assertEqual(c.state["tokens"],before)
    def test_white_exclusive_units(self):
        g,c=self.game("white");q=c.capital();c.research=98
        self.assertIsNotNone(w.train(g,c,q,"kiyotaka"))
        self.assertIsNone(w.train(g,c,q,"kiyotaka"))
        for _ in range(3):self.assertIsNotNone(w.train(g,c,q,"operative"))
        self.assertIsNone(w.train(g,c,q,"operative"))
    def test_boulder_consecutive_target(self):
        g,c=self.game("boulder");b=next(x for x in g.civs if x.id!=c.id)
        u,v=c.army[0],b.army[0];g.turn=5
        w.after_battle(g,c,[u],[v],[],True)
        g.turn=10;self.assertAlmostEqual(w.unit_factor(g,c,u,True,b.capital(),[v]),1.05)
        g.turn=20;self.assertEqual(w.unit_factor(g,c,u,True,b.capital(),[v]),1)
    def test_circus_cooldown(self):
        g,c=self.game("circus");q=c.capital();g.turn=1;w.tick(g,c)
        self.assertEqual(q.state["festival_until"],4);self.assertEqual(q.state["festival_ready"],13)
        g.turn=4;w.tick(g,c);self.assertEqual(q.state["festival_until"],4)
        g.turn=13;w.tick(g,c);self.assertEqual(q.state["festival_until"],16)
    def test_lantern_requires_naval_garrison(self):
        g,c=self.game("lantern");q=c.capital();q.terrain="coast"
        y=dict(food=0,production=0,science=0,culture=0,gold=0,faith=0)
        w.city(g,c,q,y);self.assertEqual(y["science"],0)
        w.train(g,c,q,"naval");w.city(g,c,q,y);self.assertEqual(y["science"],2)
    def test_viltrum_build_population_once(self):
        g,c=self.game("viltrum");q=c.capital();p=q.population
        w.on_build(g,c,q,"academy");w.on_build(g,c,q,"academy")
        self.assertEqual(q.population,p+1)
if __name__=="__main__":unittest.main()
