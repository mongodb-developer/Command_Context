"""Synthetic fixtures only. No real healthcare records."""

DEMO_DB = "contextcommand_demo"
SCOPE_ALL = ["context", "benefits", "providers", "pharmacy", "memory"]
SCENARIOS = {
    "Member · UHC": ("ACT-100", "EID-100"),
    "Caregiver · UHC (limited delegation)": ("ACT-200", "EID-100"),
    "Member · other payer": ("ACT-300", "EID-300"),
    "Member · eligibility-only payer": ("ACT-500", "EID-500"),
    "Unapproved delegate · UHC": ("ACT-400", "EID-100"),
}
MEMBERS = [
    {"_id":"EID-100","payer":"UHC-DEMO","c360Id":"C360-100","displayName":"Alex Demo"},
    {"_id":"EID-300","payer":"ALT-DEMO","c360Id":"C360-300","displayName":"Jordan Demo"},
    {"_id":"EID-500","payer":"EDI-DEMO","c360Id":"C360-500","displayName":"Taylor Demo"},
]
PREFERENCES = [
    {"_id":"EID-100","payer":"UHC-DEMO","topics":{"communication":"paperless","language":"English","providerPreferences":{"acceptingNewPatients":True,"zip":"60601"}}},
    {"_id":"EID-300","payer":"ALT-DEMO","topics":{"communication":"mail","language":"Spanish","providerPreferences":{"acceptingNewPatients":True,"zip":"60601"}}},
]
PAYERS = [
    {"_id":"UHC-DEMO","name":"UHC (synthetic)","path":"Native MCP — simulated","capabilities":["benefits","providers","pharmacy"]},
    {"_id":"ALT-DEMO","name":"Other payer (synthetic)","path":"Super Connector / EDI — simulated","capabilities":["benefits","providers"]},
    {"_id":"EDI-DEMO","name":"Eligibility-only payer (synthetic)","path":"X12 270/271 — simulated","capabilities":["benefits"]},
]
GRANTS = [
    {"_id":"ACT-100:EID-100","actor":"ACT-100","subject":"EID-100","payer":"UHC-DEMO","relationship":"self","active":True,"revision":1,"scopes":SCOPE_ALL},
    {"_id":"ACT-200:EID-100","actor":"ACT-200","subject":"EID-100","payer":"UHC-DEMO","relationship":"caregiver","active":True,"revision":1,"scopes":["context","benefits","providers","memory"]},
    {"_id":"ACT-300:EID-300","actor":"ACT-300","subject":"EID-300","payer":"ALT-DEMO","relationship":"self","active":True,"revision":1,"scopes":["context","benefits","providers","memory"]},
    {"_id":"ACT-500:EID-500","actor":"ACT-500","subject":"EID-500","payer":"EDI-DEMO","relationship":"self","active":True,"revision":1,"scopes":["context","benefits","providers"]},
]
PROVIDERS = [
    {"_id":"P1-UHC","payer":"UHC-DEMO","name":"Demo Lakeside Cardiology","specialty":"cardiology","zip":"60601","inNetwork":True,"acceptingNewPatients":True},
    {"_id":"P2-UHC","payer":"UHC-DEMO","name":"Demo Central Heart Clinic","specialty":"cardiology","zip":"60601","inNetwork":True,"acceptingNewPatients":False},
    {"_id":"P1-ALT","payer":"ALT-DEMO","name":"Demo River Cardiology","specialty":"cardiology","zip":"60601","inNetwork":True,"acceptingNewPatients":True},
    {"_id":"P3-UHC","payer":"UHC-DEMO","name":"Demo Northside Primary Care","specialty":"primary care","zip":"60601","inNetwork":True,"acceptingNewPatients":True},
]
BENEFITS = [
    {"_id":"EID-100","payer":"UHC-DEMO","specialistCopayUSD":35,"primaryCareCopayUSD":15,"plan":"Synthetic Choice"},
    {"_id":"EID-300","payer":"ALT-DEMO","specialistCopayUSD":60,"primaryCareCopayUSD":25,"plan":"Synthetic Select"},
    {"_id":"EID-500","payer":"EDI-DEMO","eligibility":"active (synthetic)","detail":"Copay not returned by this simulated integration"},
]
PHARMACY = [{"_id":"EID-100","payer":"UHC-DEMO","items":[{"name":"Demo Medication A","refillStatus":"eligible"}]}]

def seed(db, progress=lambda ratio, label: None):
    datasets = [("eimp_members",MEMBERS),("cp3_preferences",PREFERENCES),
                ("epmp_grants",GRANTS),("payer_config",PAYERS),
                ("providers",PROVIDERS),("benefits",BENEFITS),("pharmacy",PHARMACY)]
    for index,(name,docs) in enumerate(datasets, 1):
        for doc in docs:
            db[name].update_one({"_id":doc["_id"]},{"$setOnInsert":doc},upsert=True)
        progress(index/9, name)
    db.providers.create_index([("payer",1),("specialty",1),("zip",1),("inNetwork",1)])
    db.epmp_grants.create_index([("actor",1),("subject",1),("payer",1)])
    db.agent_memory.create_index("expiresAt",expireAfterSeconds=0)
    db.audit_events.create_index([("actor",1),("subject",1),("at",-1)])
    db.audit_events.create_index("expiresAt",expireAfterSeconds=0)
    progress(1.0,"Indexes ready")
