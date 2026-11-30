import unittest
from engine.v4.simulation import Game,load,DEFAULT_ROSTER,DEFAULT_CONFIG,ROOT
from engine.v4 import fidelity_wave5 as w
from engine.v4.victories import tourism_against

def yields():
    return dict(food=0.,production=0.,science=0.,culture=0.,gold=0.,faith=0.)

class Wave5Tests(unittest.TestCase):
    def game(self,key):
        r=[p for p in load(DEFAULT_ROSTER) if p["ability"] in (key,"qu")]
        g=Game(r,load(DEFAULT_CONFIG),42)
        return g,next(c for c in g.civs if c.ability==key)
    def war(self,g,c):
        b=next(o for o in g.civs if o.id!=c.id)
        g.wars[tuple(sorted((c.id,b.id))) ]={"start":g.turn}
        return b
    def test_all_source_coverage(self):
        entries=load(ROOT/"config/fidelity_sources.json")["entries"]
        self.assertEqual(len(entries),87)
        self.assertEqual({e["coverage"]["UA"] for e in entries},{"partial"})
        self.assertTrue(all(e["gaps"] for e in entries))
    def test_urgal_snapshot(self):
        g,c=self.game("urgal");b=self.war(g,c);g.turn=1
        w.potion_tick(g,c);u=c.army[0]
        self.assertEqual(c.state["potions"],0)
        self.assertEqual(c.state["potion_ready"],19)
        self.assertEqual(w.unit_factor(g,c,u,True,b.capital(),[],[u]),1.5)
        self.assertEqual(w.unit_factor(g,c,u,False,c.capital(),[],[u]),1)
        later=g.add_unit(c,c.capital(),"infantry",14)
        self.assertFalse(w.urgal_active(g,c,later))
        g.turn=13;self.assertFalse(w.urgal_active(g,c,u))
        c.research=28;w.potion_tick(g,c)
        self.assertEqual(c.state["potions"],2)
    def test_jin_paid_horse_recruit(self):
        g,c=self.game("jin");q=c.capital();q.buildings.add("pasture")
        g.turn=1;w.jin_tick(g,c);self.assertEqual(len(c.state["grasslands"]),2)
        g.turn=16;w.jin_tick(g,c);self.assertEqual(c.state["horses"],2)
        self.war(g,c);before=c.gold;n=len(c.army)
        w.jin_tick(g,c)
        self.assertEqual(c.state["horses"],1);self.assertEqual(len(c.army),n+1)
        self.assertEqual(before-c.gold,95)
    def test_honeycomb_thresholds(self):
        g,c=self.game("honeycomb");q=c.capital();q.state["plantations"]=5;q.buildings.add("market")
        y=yields();w.city(g,c,q,y);self.assertEqual((y["production"],y["culture"],y["food"],y["gold"]),(4,1,1,2))
    def test_laureate_one_time_recognition(self):
        g,c=self.game("laureate");u=c.army[0];u.xp=30
        g.turn=1;w.laureate_tick(g,c)
        self.assertEqual(c.state["golden_age_points"],30)
        g.turn=2;w.laureate_tick(g,c);self.assertEqual(c.state["golden_age_points"],30)
    def test_targeted_tourism(self):
        g,c=self.game("softkitty");b=next(o for o in g.civs if o.id!=c.id)
        c.tourism=10;c.state["targeted_tourism"]={str(b.id):42}
        self.assertEqual(tourism_against(c,b),52)
        self.assertEqual(tourism_against(c,c),10)
    def test_phone_mission_and_return(self):
        g,c=self.game("phone");b=next(o for o in g.civs if o.id!=c.id)
        c.research=42;g.turn=1;w.phone_tick(g,c)
        self.assertEqual(c.state["phone_mission"]["due"],25)
        g.turn=24;w.phone_tick(g,c);self.assertEqual(c.state["phones"],[])
        g.turn=25;w.phone_tick(g,c);self.assertEqual(c.state["phones"],[b.id])
        y=yields();w.city(g,c,c.capital(),y);self.assertEqual((y["science"],y["gold"],y["culture"]),(2,2,1))
        self.assertTrue(w.return_phone(g,c,b.id));self.assertEqual(c.state["phone_protection"][str(b.id)],115)
        g.turn=114;w.phone_tick(g,c);self.assertNotIn("phone_mission",c.state)
    def test_old_friend_and_keepsakes(self):
        g,c=self.game("yesterday");q=c.capital();u=c.army[0]
        self.assertIn("old_friend",u.promotions);q.buildings.add("monument");w.on_build(g,c,q,"monument")
        g.turn=1;w.yesterday_tick(g,c);c.research=14;u.hp=30
        g.turn=2;w.yesterday_tick(g,c)
        self.assertEqual((u.hp,u.state["years_together"],q.state["keepsakes"]),(55,1,1))
        self.assertEqual(c.state["memories"],3)
        c.state["memories"]=25;g.turn=3;w.yesterday_tick(g,c)
        self.assertEqual(c.state["reminiscence_until"],27);self.assertEqual(c.state["melancholy_until"],39)
    def test_atlas_exploration_no_repeat(self):
        g,c=self.game("cartographers");q=c.capital();g.side=12;g.terrain=[["grass"]*12 for _ in range(12)];q.x=q.y=5
        for t in range(1,31):g.turn=t;w.atlas_tick(g,c)
        self.assertGreater(c.state["revealed"],13)
        self.assertEqual(len(c.state["atlas_seen"]),len({tuple(p) for p in c.state["atlas_seen"]}))
        self.assertLessEqual(c.state["atlas_rewards_era"],10)
    def test_inland_water_excludes_ocean(self):
        g,c=self.game("muisca");g.side=5;g.terrain=[["grass"]*5 for _ in range(5)]
        g.terrain[0][0]=g.terrain[1][0]=g.terrain[2][2]="water"
        self.assertEqual(w.inland_water(g),{(2,2)})
    def test_muisca_binary_and_mine_cap(self):
        g,c=self.game("muisca");q=c.capital();q.buildings.add("market");q.state.update(precious=True,lake=True,mines=4)
        y=yields();w.city(g,c,q,y);self.assertEqual((y["faith"],y["culture"],y["gold"]),(3,1,3))
    def test_mcpvp_legacy_cap(self):
        g,c=self.game("mcpvp");g.turn=46;w.mcpvp_tick(g,c)
        u=c.army[0];w.after_battle(g,c,[u],[],[u]*7,True)
        self.assertEqual(c.state["legacy"],15)
        g.turn=47;w.after_battle(g,c,[u],[],[u],True);self.assertEqual(c.state["legacy"],15)
        g.turn=61;w.mcpvp_tick(g,c);self.assertEqual(c.state["match_kill_legacy"],0)
if __name__=="__main__":unittest.main()
