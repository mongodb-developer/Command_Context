"""Dependency-free policy tests using an in-memory document test double.
Run with python -m unittest discover -s tests -v from the project root.
"""
import copy
import unittest
from types import SimpleNamespace
from data import seed
from context_service import ContextService, set_caregiver_consent

def value(d, key):
    for p in key.split("."):
        d = d.get(p) if isinstance(d,dict) else None
    return d

def match(d, q):
    for k,v in q.items():
        actual=value(d,k)
        if isinstance(v,dict):
            if "$gt" in v and (actual is None or actual<=v["$gt"]): return False
            if "$ne" in v and actual==v["$ne"]: return False
        elif actual!=v: return False
    return True

class Cursor(list):
    def limit(self,n): return self[:n]

class Collection:
    def __init__(self): self.docs=[]
    def update_one(self,q,update,upsert=False):
        d=next((x for x in self.docs if match(x,q)),None)
        if d is None:
            if not upsert: return SimpleNamespace(modified_count=0)
            d={k:v for k,v in q.items() if not isinstance(v,dict)}
            d.update(copy.deepcopy(update.get("$setOnInsert",{})))
            self.docs.append(d)
        d.update(copy.deepcopy(update.get("$set",{})))
        for k,v in update.get("$inc",{}).items(): d[k]=d.get(k,0)+v
        return SimpleNamespace(modified_count=1)
    def find_one(self,q,projection=None):
        return next(iter(self.find(q,projection)),None)
    def find(self,q,projection=None):
        # Projection is not emulated; assertions exercise policy and filtering only.
        return Cursor(copy.deepcopy([x for x in self.docs if match(x,q)]))
    def insert_one(self,d): self.docs.append(copy.deepcopy(d))
    def create_index(self,*args,**kwargs): pass

class Database:
    def __init__(self): self.tables={}
    def __getitem__(self,k): return self.tables.setdefault(k,Collection())
    def __getattr__(self,k): return self[k]

class TestContext(unittest.TestCase):
    def setUp(self):
        self.db=Database()
        seed(self.db)
    def test_provider_scope_and_payer(self):
        a=ContextService(self.db,"ACT-100","EID-100")
        res=a.invoke("find_providers",{"specialty":"cardiology","zip":"60601"})
        self.assertTrue(res["ok"])
        self.assertEqual([p["name"] for p in res["data"]["providers"]],["Demo Lakeside Cardiology"])
        b=ContextService(self.db,"ACT-300","EID-300")
        res=b.invoke("find_providers",{"specialty":"cardiology","zip":"60601"})
        self.assertEqual([p["name"] for p in res["data"]["providers"]],["Demo River Cardiology"])
    def test_delegate_denial_and_revocation(self):
        s=ContextService(self.db,"ACT-200","EID-100")
        self.assertFalse(s.invoke("get_pharmacy")["ok"])
        self.assertTrue(s.invoke("get_benefits")["ok"])
        set_caregiver_consent(self.db,False)
        self.assertFalse(s.invoke("get_benefits")["ok"])
        self.assertFalse(s.invoke("get_memory")["ok"])
        self.assertTrue(any(not d["allowed"] for d in self.db.audit_events.docs))
        seed(self.db)
        self.assertIsNone(s.grant())
    def test_durable_memory_and_revision(self):
        s=ContextService(self.db,"ACT-200","EID-100")
        s.invoke("find_providers",{"specialty":"cardiology","zip":"60601"})
        fresh=ContextService(self.db,"ACT-200","EID-100")
        self.assertEqual(fresh.invoke("get_memory")["data"]["lastSpecialty"],"cardiology")
        set_caregiver_consent(self.db,False)
        set_caregiver_consent(self.db,True)
        self.assertIn("status",fresh.invoke("get_memory")["data"])
    def test_no_grant_or_cross_subject(self):
        self.assertFalse(ContextService(self.db,"ACT-400","EID-100").invoke("get_benefits")["ok"])
        self.assertFalse(ContextService(self.db,"ACT-100","EID-300").invoke("get_benefits")["ok"])
    def test_eligibility_only_route(self):
        s=ContextService(self.db,"ACT-500","EID-500")
        self.assertIn("X12",s.invoke("get_benefits")["route"])
        self.assertFalse(s.invoke("find_providers",{"specialty":"cardiology","zip":"60601"})["ok"])

if __name__=="__main__": unittest.main()
