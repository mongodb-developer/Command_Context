"""Server-side tool execution. Simulated identity, never trust LLM-supplied IDs."""
from datetime import datetime, timedelta, timezone
from uuid import uuid4

def now():
    return datetime.now(timezone.utc)

class ContextService:
    def __init__(self, db, actor, subject):
        self.db, self.actor, self.subject = db, actor, subject
        self.trace = []
        self.run_id = str(uuid4())

    def member(self):
        return self.db.eimp_members.find_one({"_id":self.subject})

    def grant(self):
        member = self.member()
        if not member:
            return None
        grant = self.db.epmp_grants.find_one({"actor":self.actor,"subject":self.subject,"payer":member["payer"]})
        if not grant or not grant.get("active"):
            return None
        expires = grant.get("expiresAt")
        if expires and (expires.replace(tzinfo=timezone.utc) if expires.tzinfo is None else expires) <= now():
            return None
        return grant

    def route(self):
        member = self.member()
        return self.db.payer_config.find_one({"_id":member["payer"]}) if member else None

    def audit(self, tool, allowed, reason, payer=None, revision=None):
        t = now()
        event = {"actor":self.actor,"subject":self.subject,"payer":payer,"runId":self.run_id,
                 "tool":tool,"allowed":allowed,"reason":reason,"consentRevision":revision,
                 "at":t,"expiresAt":t+timedelta(days=30)}
        self.db.audit_events.insert_one(event.copy())
        self.trace.append({k:v for k,v in event.items() if k not in ("expiresAt","actor","subject","runId","at")})

    def invoke(self, name, args=None):
        args = args or {}
        scopes = {"get_consumer_context":"context","get_benefits":"benefits","find_providers":"providers",
                  "get_pharmacy":"pharmacy","get_memory":"memory"}
        scope = scopes.get(name)
        member, grant, route = self.member(), self.grant(), self.route()
        payer = member["payer"] if member else None
        rev = grant["revision"] if grant else None
        if not scope or not grant or scope not in grant["scopes"] or not route or (scope in ("benefits","providers","pharmacy") and scope not in route["capabilities"]):
            self.audit(name,False,"No valid grant, scope, or payer capability",payer,rev)
            return {"ok":False,"error":"Access denied by the simulated UHG policy service."}
        # Only the server-bound identity can determine the document filter.
        key = {"_id":self.subject,"payer":payer}
        memid = f"{self.actor}:{self.subject}:{payer}"
        result = {}
        if name == "get_consumer_context":
            pref = self.db.cp3_preferences.find_one(key, {"_id":0,"topics":1})
            result = {"displayName":member["displayName"],"relationship":grant["relationship"],
                      "preferences":pref.get("topics",{}) if pref else {}, "payer":route["name"]}
        elif name == "get_benefits":
            result = self.db.benefits.find_one(key, {"_id":0,"payer":0}) or {"status":"not available"}
        elif name == "get_pharmacy":
            result = self.db.pharmacy.find_one(key, {"_id":0,"payer":0}) or {"status":"not available"}
        elif name == "find_providers":
            specialty = str(args.get("specialty","")).strip().lower()[:60]
            zipcode = str(args.get("zip","")).strip()
            if specialty not in {"cardiology","primary care"} or len(zipcode)!=5 or not zipcode.isdigit():
                self.audit(name,False,"Invalid demo specialty or ZIP",payer,rev)
                return {"ok":False,"error":"Demo accepts cardiology or primary care, and a five-digit ZIP."}
            pref = self.db.cp3_preferences.find_one(key, {"topics.providerPreferences":1}) if "context" in grant["scopes"] else None
            query = {"payer":payer,"specialty":specialty,"zip":zipcode,"inNetwork":True}
            if pref and pref["topics"]["providerPreferences"].get("acceptingNewPatients"):
                query["acceptingNewPatients"] = True
            result = {"providers":list(self.db.providers.find(query,{"_id":0,"payer":0}).limit(10))}
            # Store only a minimal preference/workflow checkpoint, not model text or tool payloads.
            latest = self.grant()
            if latest and "memory" in latest["scopes"] and "providers" in latest["scopes"] and latest["revision"] == rev:
                self.db.agent_memory.update_one({"_id":memid},{"$set":{
                    "actor":self.actor,"subject":self.subject,"payer":payer,"consentRevision":rev,
                    "lastSpecialty":specialty,"lastZip":zipcode,"updatedAt":now(),
                    "expiresAt":now()+timedelta(days=7)}},upsert=True)
        elif name == "get_memory":
            memory = self.db.agent_memory.find_one({"_id":memid,"payer":payer,"consentRevision":rev,"expiresAt":{"$gt":now()}},{"_id":0,"lastSpecialty":1,"lastZip":1})
            result = memory or {"status":"No eligible saved workflow checkpoint"}
        # Re-check before disclosure. Not a substitute for atomic production authorization.
        latest = self.grant()
        if not latest or latest["revision"] != rev or scope not in latest["scopes"]:
            self.audit(name,False,"Grant changed before result disclosure",payer,rev)
            return {"ok":False,"error":"Access denied: grant changed."}
        self.audit(name,True,"Live policy check passed",payer,rev)
        return {"ok":True,"route":route["path"],"source":name,"data":result}

def set_caregiver_consent(db, active):
    result = db.epmp_grants.update_one({"_id":"ACT-200:EID-100","active":{"$ne":active}},
        {"$set":{"active":active,"changedAt":now()},"$inc":{"revision":1}})
    return result.modified_count
