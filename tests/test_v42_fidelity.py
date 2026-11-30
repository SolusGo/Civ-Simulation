import unittest
from engine.v4.simulation import Game,load,DEFAULT_CONFIG,DEFAULT_ROSTER,ROOT
from engine.v4.fidelity import qu_biomass,qu_tick,arachnid_tick,apply_city,apply_percent,possession_terms,wealthy_tick

class FidelityTests(unittest.TestCase):
    def setUp(self):
        self.roster=load(DEFAULT_ROSTER);self.cfg=load(DEFAULT_CONFIG)
    def game(self,key,other="qu"):
        if key==other:other="t1"
        g=Game([p for p in self.roster if p["ability"] in (key,other)],self.cfg,19)
        return g,next(c for c in g.civs if c.ability==key)
    def test_all_87_source_pins(self):
        d=load(ROOT/"config/fidelity_sources.json")["entries"]
        self.assertEqual(len(d),87)
        self.assertEqual({p["ability"] for p in self.roster},{e["id"] for e in d})
        self.assertTrue(all(len(e["blob_sha"])==40 and e["path"] and e["repository"] for e in d))
        self.assertTrue(all(e["gaps"] and set(e["coverage"])=={"UA","UU","UB"} for e in d))
    def test_qu_biomass_caps_and_era(self):
        g,c=self.game("qu")
        qu_biomass(c,1,10);qu_biomass(c,1,8);self.assertEqual(c.state["biomass"],3)
        qu_biomass(c,2,3);qu_biomass(c,3,3);qu_biomass(c,4,3)
        self.assertEqual(c.state["biomass"],10)
        c.state["biomass"]=0;c.research=28;qu_tick(g,c);qu_tick(g,c)
        self.assertEqual(c.state["biomass"],4)
    def test_qu_install_cost_and_loss(self):
        g,c=self.game("qu");b=next(x for x in g.civs if x.id!=c.id)
        q=b.capital();g.capture(c,b,q);q.population=6;q.occupation=0;c.research=45;c.state["biomass"]=5;c.state["biomass_era"]=c.era;c.aim="Science"
        qu_tick(g,c);self.assertEqual(c.state["biomass"],5)
        q.buildings.add("courthouse");qu_tick(g,c)
        self.assertEqual(c.state["biomass"],0);self.assertEqual(q.population,5)
        self.assertEqual(c.state["forms"][str(q.id)],"cognitive")
        y={"science":100,"production":100,"food":100};apply_percent(g,c,q,y)
        self.assertAlmostEqual(y["science"],112);self.assertEqual(y["production"],90)
    def test_arachnid_capacity_cooldown_and_occupation(self):
        g,c=self.game("arachnid");c.state.update(spawn=1000,evolution=3);g.turn=1
        arachnid_tick(g,c);self.assertIn("intelligence1",c.state["nodes"])
        self.assertEqual(c.state["capacity"],5);self.assertEqual(c.state["occupied_cp"],1)
        self.assertEqual(c.state["spawn"],957);g.turn=2;arachnid_tick(g,c);self.assertEqual(c.state["occupied_cp"],1)
        c.capital().occupation=5;balance=c.state["spawn"];g.turn=4;arachnid_tick(g,c);self.assertEqual(c.state["spawn"],balance)
    def test_marathon_possession(self):
        self.assertEqual(possession_terms("freehold",0),(9,90,1))
        self.assertEqual(possession_terms("dominion",0),(6,36,1))
        self.assertEqual(possession_terms("ultimate",7,8),(3,129,8))
        self.assertEqual(possession_terms("princedom",7,mastery=12),(9,24,1))
    def test_city_yield_contracts(self):
        g,c=self.game("summer");q=c.capital();g.turn=39;y=dict(food=0,production=0,culture=0,science=0,gold=0,faith=0)
        apply_city(g,c,q,y);self.assertEqual(y["food"],1);self.assertEqual(y["production"],0)
        g.turn=40;y=dict.fromkeys(y,0);apply_city(g,c,q,y);self.assertEqual((y["food"],y["production"],y["culture"]),(0,2,1))
    def test_wealthy_audit_conservation(self):
        g,c=self.game("wealthy");b=next(x for x in g.civs if x.id!=c.id);b.gold=1000;b.state["last_gpt"]=35;g.turn=75;total=c.gold+b.gold
        wealthy_tick(g,c);self.assertEqual(b.gold,950)
        for t in range(76,81):g.turn=t;wealthy_tick(g,c)
        self.assertEqual(b.gold,915);self.assertEqual(c.gold+b.gold,total)
if __name__=="__main__":unittest.main()
