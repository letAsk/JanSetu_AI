import sys
sys.stderr = sys.stdout  # merge stderr into stdout

from app import app  # noqa - loads Flask config + DB

with app.app_context():
    from database.mongo import get_db
    db = get_db()

    # Workers
    workers = list(db.workers.find())
    print("WORKERS_COUNT=" + str(len(workers)))
    for w in workers:
        print("WORKER|" + str(w.get("name")) + "|" + str(w.get("department_id")) + "|" + str(w.get("is_active")))

    # Recent complaints
    for c in db.complaints.find({}, {"department":1,"status":1,"worker_id":1,"ref_id":1}).sort("_id",-1).limit(5):
        print("COMPLAINT|" + str(c.get("ref_id","?")) + "|" + str(c.get("department")) + "|" + str(c.get("status")) + "|" + str(c.get("worker_id")))

    # Dept officers
    officers = list(db.dept_officers.find())
    print("OFFICERS_COUNT=" + str(len(officers)))
    for o in officers:
        print("OFFICER|" + str(o.get("name")) + "|" + str(o.get("department_id")))

    # Pool test
    from services.smart_assignment import get_worker_pool, _resolve_dept_variants, HARD_LIMIT
    pending = db.complaints.find_one({"status": "Pending"})
    if pending:
        dept = str(pending.get("department",""))
        print("TEST_DEPT=" + dept)
        print("VARIANTS=" + str(_resolve_dept_variants(dept)))
        pool = get_worker_pool(db, dept)
        print("POOL_SIZE=" + str(len(pool)))
        for p in pool:
            print("POOL_WORKER|" + p["name"] + "|load=" + str(p["active_tasks"]) + "|cap=" + str(p["at_capacity"]))
    else:
        print("NO_PENDING_COMPLAINTS")
