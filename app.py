# app.py - Python Backend - Sirf Python, isme HTML nahi hai
from flask import Flask, jsonify, request, send_from_directory
from flask_cors import CORS
import copy, time

app = Flask(__name__)
CORS(app)

MEMBERS = [
    {"id":"m1","name":"Aarav Sharma"},
    {"id":"m2","name":"Priya Verma"},
    {"id":"m3","name":"Rohan Gupta"},
    {"id":"m4","name":"【entity-Sana Khan¦canonical_name=Sana Khan】"},
]

def seed():
    from datetime import datetime, timedelta
    def d(days, hour):
        dt = datetime.now() + timedelta(days=days)
        return dt.replace(hour=hour, minute=0, second=0, microsecond=0).isoformat()
    data = [
        ("Python Basics","Aarav Sharma","Programming","Beginner",60,2),
        ("JavaScript & DOM","Aarav Sharma","Programming","Intermediate",60,3),
        ("Spoken English","Priya Verma","Language","Beginner",30,2),
        ("French Basics","Priya Verma","Language","Beginner",60,3),
        ("Figma UI Design","Rohan Gupta","Design","Intermediate",60,3),
        ("Photoshop Basics","Rohan Gupta","Design","Beginner",30,2),
        ("Guitar Basics","【entity-Sana Khan¦canonical_name=Sana Khan】","Music","Beginner",30,2),
        ("Piano Chords","【entity-Sana Khan¦canonical_name=Sana Khan】","Music","Intermediate",60,4),
        ("Maths - Calculus","Aarav Sharma","Academic","Advanced",60,4),
        ("Physics - Mechanics","Priya Verma","Academic","Intermediate",60,3),
        ("Canva Design","【entity-Sana Khan¦canonical_name=Sana Khan】","Design","Beginner",30,1),
        ("C++ DSA","Rohan Gupta","Programming","Advanced",60,5),
    ]
    mid = {"Aarav Sharma":"m1","Priya Verma":"m2","Rohan Gupta":"m3","Sana Khan":"m4"}
    offers = []
    for i,o in enumerate(data):
        offers.append({"id":f"o{i+1}","title":o[0],"mentor":o[1],"mentorId":mid[o[1]],"cat":o[2],"level":o[3],"dur":o[4],"cost":o[5],"ratings":[5,4,5,4],"slots":[d(1,10),d(1,14),d(2,11),d(3,16)]})
    users = {m["id"]:{"name":m["name"],"balance":10,"ledger":[{"date":time.time(),"amt":0,"desc":"Starting credits","sid":"-"}]} for m in MEMBERS}
    return {"offers":offers,"bookings":[],"users":users,"seq":1000}

STATE = seed()

def is_taken(oid, slot):
    return any(b["offerId"]==oid and b["slot"]==slot and b["status"]=="Booked" for b in STATE["bookings"])

@app.route("/")
def home():
    return send_from_directory(".", "index.html")

@app.route("/api/state")
def state():
    return jsonify(STATE)

@app.route("/api/members")
def members():
    return jsonify(MEMBERS)

@app.route("/api/reset", methods=["POST"])
def reset():
    global STATE
    STATE = seed()
    return jsonify({"ok":True,"msg":"Reset done"})

@app.route("/api/book", methods=["POST"])
def book():
    d = request.json
    o = next((x for x in STATE["offers"] if x["id"]==d["offerId"]), None)
    u = STATE["users"][d["userId"]]
    from datetime import datetime
    if o["mentorId"]==d["userId"]:
        return jsonify({"ok":False,"msg":"❌ Cannot book your own offer"})
    if datetime.fromisoformat(d["slot"]) < datetime.now():
        return jsonify({"ok":False,"msg":"❌ Slot in past"})
    if is_taken(o["id"], d["slot"]):
        return jsonify({"ok":False,"msg":"❌ Slot taken"})
    if u["balance"] < o["cost"]:
        return jsonify({"ok":False,"msg":f"❌ Not enough credits. Need {o['cost']}, have {u['balance']}"})
    act = [b for b in STATE["bookings"] if b["learnerId"]==d["userId"] and b["status"]=="Booked"]
    if len(act) >= 3:
        return jsonify({"ok":False,"msg":"❌ Max 3 active"})
    ns = datetime.fromisoformat(d["slot"]); ne = ns.timestamp() + o["dur"]*60
    for b in act:
        s = datetime.fromisoformat(b["slot"]).timestamp(); e = s + b["dur"]*60
        if ns.timestamp() < e and ne > s:
            return jsonify({"ok":False,"msg":"❌ Overlaps"})
    STATE["seq"] += 1
    bid = f"BK{STATE['seq']}"
    STATE["bookings"].append({"id":bid,"offerId":o["id"],"title":o["title"],"mentor":o["mentor"],"mentorId":o["mentorId"],"learner":u["name"],"learnerId":d["userId"],"slot":d["slot"],"dur":o["dur"],"cost":o["cost"],"cat":o["cat"],"status":"Booked","rated":False})
    u["balance"] -= o["cost"]
    u["ledger"].append({"date":time.time(),"amt":-o["cost"],"desc":"Booking - "+o["title"],"sid":bid})
    return jsonify({"ok":True,"msg":f"✅ Booked! ID: {bid}"})

@app.route("/api/cancel", methods=["POST"])
def cancel():
    b = next((x for x in STATE["bookings"] if x["id"]==request.json["id"]), None)
    if not b or b["status"]!="Booked":
        return jsonify({"ok":False,"msg":"❌ Cannot cancel"})
    from datetime import datetime
    diff = (datetime.fromisoformat(b["slot"]) - datetime.now()).total_seconds()/3600
    refund = b["cost"] if diff>=2 else int(b["cost"]*0.5)
    b["status"]="Cancelled"
    u = STATE["users"][b["learnerId"]]
    u["balance"] += refund
    u["ledger"].append({"date":time.time(),"amt":refund,"desc":f"Refund ({'Full' if diff>=2 else '50%'}) - {b['title']}","sid":b["id"]})
    return jsonify({"ok":True,"msg":f"✅ Cancelled. Refund: {refund}"})

@app.route("/api/complete", methods=["POST"])
def complete():
    b = next((x for x in STATE["bookings"] if x["id"]==request.json["id"]), None)
    if not b or b["status"]!="Booked":
        return jsonify({"ok":False,"msg":"❌ Cannot complete"})
    from datetime import datetime
    if datetime.fromisoformat(b["slot"]) > datetime.now():
        return jsonify({"ok":False,"msg":"❌ Cannot complete before start"})
    b["status"]="Completed"
    m = STATE["users"][b["mentorId"]]
    m["balance"] += b["cost"]
    m["ledger"].append({"date":time.time(),"amt":b["cost"],"desc":"Earning - "+b["title"],"sid":b["id"]})
    return jsonify({"ok":True,"msg":f"✅ Completed. Mentor +{b['cost']}"})

@app.route("/api/rate", methods=["POST"])
def rate():
    b = next((x for x in STATE["bookings"] if x["id"]==request.json["id"]), None)
    if not b or b["status"]!="Completed" or b["rated"]:
        return jsonify({"ok":False,"msg":"❌ Already rated"})
    b["rated"]=True; b["rating"]=request.json["rating"]
    o = next((x for x in STATE["offers"] if x["id"]==b["offerId"]), None)
    o["ratings"].append(request.json["rating"])
    return jsonify({"ok":True,"msg":"✅ Rated"})

@app.route("/api/offer", methods=["POST"])
def offer():
    d = request.json
    if not d.get("title") or not d.get("slots"):
        return jsonify({"ok":False,"msg":"❌ Title + slot chahiye"})
    if not d.get("cost") or int(d["cost"])<1 or int(d["cost"])>5:
        return jsonify({"ok":False,"msg":"❌ Cost 1-5"})
    u = STATE["users"][d["userId"]]
    STATE["offers"].append({"id":f"o{len(STATE['offers'])+1}","title":d["title"],"mentor":u["name"],"mentorId":d["userId"],"cat":d["cat"],"level":d["level"],"dur":int(d["dur"]),"cost":int(d["cost"]),"ratings":[],"slots":d["slots"]})
    return jsonify({"ok":True,"msg":"✅ Offer created"})

if __name__=="__main__":
    app.run(debug=True, port=5000)