BEGIN TRANSACTION;
CREATE TABLE bills_insurance__commitments (
    id INTEGER PRIMARY KEY,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    review_status TEXT NOT NULL DEFAULT 'confirmed',
    source TEXT NOT NULL DEFAULT 'person',
    batch_id INTEGER,
    edited_by_person INTEGER NOT NULL DEFAULT 0,
    deleted_at TEXT,
    name TEXT,
    kind TEXT,
    category TEXT,
    provider INTEGER REFERENCES people__people(id) ON DELETE SET NULL,
    amount INTEGER,
    frequency TEXT,
    next_due TEXT,
    covers TEXT,
    vehicle INTEGER,
    place INTEGER,
    reference TEXT,
    notes TEXT
, reference_last4 TEXT, global_id TEXT, row_revision INTEGER NOT NULL DEFAULT 0);
INSERT INTO "bills_insurance__commitments" VALUES(1,'2026-12-24T20:08:10+00:00','2026-12-24T20:08:10+00:00','confirmed','person',NULL,0,NULL,'Family car insurance','policy','vehicle',NULL,18500,'yearly','2027-01-11','Example vehicle cover description; check the policy for exclusions',1,NULL,NULL,NULL,'••••6639','417e19ad-86bd-47b7-9d7a-ff6d36c1bd07',1);
CREATE TABLE core__audit (
    id INTEGER PRIMARY KEY,
    at TEXT NOT NULL,
    actor TEXT NOT NULL,
    action TEXT NOT NULL,
    table_name TEXT NOT NULL,
    record_id INTEGER NOT NULL,
    before TEXT,
    after TEXT,
    batch_id INTEGER
);
INSERT INTO "core__audit" VALUES(1,'2026-12-24T20:08:10+00:00','person','create','people__people',1,NULL,'{"lives_here": 1, "name": "Sam Taylor"}',NULL);
INSERT INTO "core__audit" VALUES(2,'2026-12-24T20:08:10+00:00','person','update','people__people',1,'{"birthday": null, "email": null, "notes": null, "phone": null, "relationship": null}','{"birthday": "1993-07-25", "email": "sam.taylor@example.com", "notes": "Works at Initech. In the office on Tuesdays and Thursdays, at home otherwise.", "phone": "07700 900123", "relationship": "other"}',NULL);
INSERT INTO "core__audit" VALUES(3,'2026-12-24T20:08:10+00:00','person','create','people__people',2,NULL,'{"address": "Leeds", "lives_here": 0, "name": "Chris Taylor", "notes": "Sam''s brother. Number still to add.", "relationship": "family"}',NULL);
INSERT INTO "core__audit" VALUES(4,'2026-12-24T20:08:10+00:00','person','create','people__people',3,NULL,'{"email": "priya.shah@example.com", "lives_here": 0, "name": "Priya Shah", "notes": "Lives two streets away. Has a spare key.", "phone": "07700 900456", "relationship": "friend"}',NULL);
INSERT INTO "core__audit" VALUES(5,'2026-12-24T20:08:10+00:00','person','create','people__people',4,NULL,'{"address": "Flat 4, downstairs", "lives_here": 0, "name": "Mr Okafor", "phone": "020 7946 0123", "relationship": "neighbour"}',NULL);
INSERT INTO "core__audit" VALUES(6,'2026-12-24T20:08:10+00:00','person','create','people__people',5,NULL,'{"lives_here": 0, "name": "Northgate Lettings", "notes": "Landlord''s agent. Emergency repairs line, day or night.", "phone": "0161 496 0000", "relationship": "professional"}',NULL);
INSERT INTO "core__audit" VALUES(7,'2026-12-24T20:08:10+00:00','person','create','people__people',6,NULL,'{"lives_here": 0, "name": "Initech", "notes": "Sam''s work.", "phone": "0161 496 0500", "relationship": "professional"}',NULL);
INSERT INTO "core__audit" VALUES(8,'2026-12-24T20:08:10+00:00','person','create','people__people',7,NULL,'{"lives_here": 0, "name": "Example Water UK", "phone": "07700 900790"}',NULL);
INSERT INTO "core__audit" VALUES(9,'2026-12-24T20:08:10+00:00','person','create','people__people',8,NULL,'{"lives_here": 0, "name": "Example Water Faults UK", "phone": "07700 900791"}',NULL);
INSERT INTO "core__audit" VALUES(10,'2026-12-24T20:08:10+00:00','person','create','people__roles',1,NULL,'{"person": 2, "priority": 1, "role": "emergency_contact"}',NULL);
INSERT INTO "core__audit" VALUES(11,'2026-12-24T20:08:10+00:00','person','create','people__roles',2,NULL,'{"person": 3, "priority": 2, "role": "key_holder"}',NULL);
INSERT INTO "core__audit" VALUES(12,'2026-12-24T20:08:10+00:00','person','create','people__roles',3,NULL,'{"person": 4, "priority": 3, "role": "neighbour"}',NULL);
INSERT INTO "core__audit" VALUES(13,'2026-12-24T20:08:10+00:00','person','create','people__roles',4,NULL,'{"notes": "Landlord: leaks, heating, broken locks.", "person": 5, "priority": 4, "role": "other"}',NULL);
INSERT INTO "core__audit" VALUES(14,'2026-12-24T20:08:10+00:00','person','create','people__roles',5,NULL,'{"person": 6, "priority": 5, "role": "workplace"}',NULL);
INSERT INTO "core__audit" VALUES(15,'2026-12-24T20:08:10+00:00','person','create','people__important_info',1,NULL,'{"detail": "Coeliac disease: strictly gluten free.", "kind": "dietary", "person": 1}',NULL);
INSERT INTO "core__audit" VALUES(16,'2026-12-24T20:08:10+00:00','person','create','stock__places',1,NULL,'{"name": "Kitchen"}',NULL);
INSERT INTO "core__audit" VALUES(17,'2026-12-24T20:08:10+00:00','person','create','stock__places',2,NULL,'{"name": "Hall"}',NULL);
INSERT INTO "core__audit" VALUES(18,'2026-12-24T20:08:10+00:00','person','create','stock__places',3,NULL,'{"name": "Outside"}',NULL);
INSERT INTO "core__audit" VALUES(19,'2026-12-24T20:08:10+00:00','person','create','stock__places',4,NULL,'{"inside": 1, "name": "Kitchen cupboard"}',NULL);
INSERT INTO "core__audit" VALUES(20,'2026-12-24T20:08:10+00:00','person','create','stock__places',5,NULL,'{"inside": 1, "name": "Under the sink"}',NULL);
INSERT INTO "core__audit" VALUES(21,'2026-12-24T20:08:10+00:00','person','create','stock__places',6,NULL,'{"inside": 2, "name": "Hall cupboard", "notes": "Next to the boiler."}',NULL);
INSERT INTO "core__audit" VALUES(22,'2026-12-24T20:08:10+00:00','person','create','stock__places',7,NULL,'{"inside": 3, "name": "Bike shed"}',NULL);
INSERT INTO "core__audit" VALUES(23,'2026-12-24T20:08:10+00:00','person','create','stock__places',8,NULL,'{"inside": 1, "name": "Windowsill"}',NULL);
INSERT INTO "core__audit" VALUES(24,'2026-12-24T20:08:10+00:00','person','create','stock__connections',1,NULL,'{"connects_to": 1, "kind": "door", "place": 2}',NULL);
INSERT INTO "core__audit" VALUES(25,'2026-12-24T20:08:10+00:00','person','create','stock__connections',2,NULL,'{"connects_to": 3, "kind": "outside_door", "notes": "Front door.", "place": 2}',NULL);
INSERT INTO "core__audit" VALUES(26,'2026-12-24T20:08:10+00:00','person','create','stock__items',1,NULL,'{"category": "water", "drinking": 1, "minimum": 9.0, "name": "Bottled water (6 x 2 L)", "unit": "litres"}',NULL);
INSERT INTO "core__audit" VALUES(27,'2026-12-24T20:08:10+00:00','person','create','stock__lots',1,NULL,'{"expires": "2027-08-21", "item": 1, "place": 6, "quantity": 0.0}',NULL);
INSERT INTO "core__audit" VALUES(28,'2026-12-24T20:08:10+00:00','person','update','stock__items',1,'{"quantity": null}','{"quantity": 0.0}',NULL);
INSERT INTO "core__audit" VALUES(29,'2026-12-24T20:08:10+00:00','person','create','stock__items',2,NULL,'{"category": "water", "drinking": 0, "name": "Distilled water (for the iron)", "notes": "For the steam iron. Not for drinking.", "unit": "litres"}',NULL);
INSERT INTO "core__audit" VALUES(30,'2026-12-24T20:08:10+00:00','person','create','stock__lots',2,NULL,'{"item": 2, "place": 5, "quantity": 1.0}',NULL);
INSERT INTO "core__audit" VALUES(31,'2026-12-24T20:08:10+00:00','person','update','stock__items',2,'{"quantity": null}','{"quantity": 1.0}',NULL);
INSERT INTO "core__audit" VALUES(32,'2026-12-24T20:08:10+00:00','person','create','stock__items',3,NULL,'{"category": "pantry", "minimum": 2.0, "name": "Gluten-free pasta", "unit": "packs"}',NULL);
INSERT INTO "core__audit" VALUES(33,'2026-12-24T20:08:10+00:00','person','create','stock__lots',3,NULL,'{"expires": "2027-06-22", "item": 3, "place": 4, "quantity": 2.0}',NULL);
INSERT INTO "core__audit" VALUES(34,'2026-12-24T20:08:10+00:00','person','update','stock__items',3,'{"expires": null, "quantity": null}','{"expires": "2027-06-22", "quantity": 2.0}',NULL);
INSERT INTO "core__audit" VALUES(35,'2026-12-24T20:08:10+00:00','person','create','stock__items',4,NULL,'{"category": "pantry", "minimum": 4.0, "name": "Tinned soup", "unit": "tins"}',NULL);
INSERT INTO "core__audit" VALUES(36,'2026-12-24T20:08:10+00:00','person','create','stock__lots',4,NULL,'{"expires": "2027-11-09", "item": 4, "place": 4, "quantity": 4.0}',NULL);
INSERT INTO "core__audit" VALUES(37,'2026-12-24T20:08:10+00:00','person','update','stock__items',4,'{"expires": null, "quantity": null}','{"expires": "2027-11-09", "quantity": 4.0}',NULL);
INSERT INTO "core__audit" VALUES(38,'2026-12-24T20:08:10+00:00','person','create','stock__items',5,NULL,'{"category": "pantry", "minimum": 1.0, "name": "Oat milk", "unit": "cartons"}',NULL);
INSERT INTO "core__audit" VALUES(39,'2026-12-24T20:08:10+00:00','person','create','stock__lots',5,NULL,'{"expires": "2026-12-30", "item": 5, "place": 4, "quantity": 0.0}',NULL);
INSERT INTO "core__audit" VALUES(40,'2026-12-24T20:08:10+00:00','person','update','stock__items',5,'{"quantity": null}','{"quantity": 0.0}',NULL);
INSERT INTO "core__audit" VALUES(41,'2026-12-24T20:08:10+00:00','person','create','stock__items',6,NULL,'{"category": "first_aid", "minimum": 1.0, "name": "Paracetamol", "unit": "packs"}',NULL);
INSERT INTO "core__audit" VALUES(42,'2026-12-24T20:08:10+00:00','person','create','stock__lots',6,NULL,'{"expires": "2027-05-23", "item": 6, "place": 4, "quantity": 1.0}',NULL);
INSERT INTO "core__audit" VALUES(43,'2026-12-24T20:08:10+00:00','person','update','stock__items',6,'{"expires": null, "quantity": null}','{"expires": "2027-05-23", "quantity": 1.0}',NULL);
INSERT INTO "core__audit" VALUES(44,'2026-12-24T20:08:10+00:00','person','create','stock__items',7,NULL,'{"category": "first_aid", "name": "Plasters", "unit": "plasters"}',NULL);
INSERT INTO "core__audit" VALUES(45,'2026-12-24T20:08:10+00:00','person','create','stock__lots',7,NULL,'{"item": 7, "place": 4, "quantity": 20.0}',NULL);
INSERT INTO "core__audit" VALUES(46,'2026-12-24T20:08:10+00:00','person','update','stock__items',7,'{"quantity": null}','{"quantity": 20.0}',NULL);
INSERT INTO "core__audit" VALUES(47,'2026-12-24T20:08:10+00:00','person','create','stock__items',8,NULL,'{"category": "power", "minimum": 1.0, "name": "Torch", "unit": "torches"}',NULL);
INSERT INTO "core__audit" VALUES(48,'2026-12-24T20:08:10+00:00','person','create','stock__lots',8,NULL,'{"item": 8, "place": 6, "quantity": 1.0}',NULL);
INSERT INTO "core__audit" VALUES(49,'2026-12-24T20:08:10+00:00','person','update','stock__items',8,'{"quantity": null}','{"quantity": 1.0}',NULL);
INSERT INTO "core__audit" VALUES(50,'2026-12-24T20:08:10+00:00','person','create','stock__items',9,NULL,'{"category": "power", "minimum": 4.0, "name": "AA batteries", "unit": "batteries"}',NULL);
INSERT INTO "core__audit" VALUES(51,'2026-12-24T20:08:10+00:00','person','create','stock__lots',9,NULL,'{"item": 9, "place": 6, "quantity": 2.0}',NULL);
INSERT INTO "core__audit" VALUES(52,'2026-12-24T20:08:10+00:00','person','update','stock__items',9,'{"quantity": null}','{"quantity": 2.0}',NULL);
INSERT INTO "core__audit" VALUES(53,'2026-12-24T20:08:10+00:00','person','create','stock__items',10,NULL,'{"category": "cleaning", "minimum": 1.0, "name": "Washing-up liquid", "unit": "bottles"}',NULL);
INSERT INTO "core__audit" VALUES(54,'2026-12-24T20:08:10+00:00','person','create','stock__lots',10,NULL,'{"item": 10, "place": 5, "quantity": 1.0}',NULL);
INSERT INTO "core__audit" VALUES(55,'2026-12-24T20:08:10+00:00','person','update','stock__items',10,'{"quantity": null}','{"quantity": 1.0}',NULL);
INSERT INTO "core__audit" VALUES(56,'2026-12-24T20:08:10+00:00','person','create','stock__items',11,NULL,'{"category": "other", "minimum": 1.0, "name": "Bike inner tube", "unit": "tubes"}',NULL);
INSERT INTO "core__audit" VALUES(57,'2026-12-24T20:08:10+00:00','person','create','stock__lots',11,NULL,'{"item": 11, "place": 7, "quantity": 1.0}',NULL);
INSERT INTO "core__audit" VALUES(58,'2026-12-24T20:08:10+00:00','person','update','stock__items',11,'{"quantity": null}','{"quantity": 1.0}',NULL);
INSERT INTO "core__audit" VALUES(59,'2026-12-24T20:08:10+00:00','person','create','stock__items',12,NULL,'{"category": "hardware", "name": "Picture hooks", "unit": "packs"}',NULL);
INSERT INTO "core__audit" VALUES(60,'2026-12-24T20:08:10+00:00','person','create','stock__lots',12,NULL,'{"item": 12, "place": 6, "quantity": 1.0}',NULL);
INSERT INTO "core__audit" VALUES(61,'2026-12-24T20:08:10+00:00','person','update','stock__items',12,'{"quantity": null}','{"quantity": 1.0}',NULL);
INSERT INTO "core__audit" VALUES(62,'2026-12-24T20:08:10+00:00','person','create','stock__movements',1,NULL,'{"amount": 12.0, "currency": null, "happened_on": "2026-12-16", "item": 1, "lot": 1, "notes": "After the storm warning on the news.", "paid_total": null, "price_basis": null, "reason": "bought"}',NULL);
INSERT INTO "core__audit" VALUES(63,'2026-12-24T20:08:10+00:00','person','update','stock__lots',1,'{"quantity": 0}','{"quantity": 12.0}',NULL);
INSERT INTO "core__audit" VALUES(64,'2026-12-24T20:08:10+00:00','person','update','stock__items',1,'{"expires": null, "quantity": 0.0}','{"expires": "2027-08-21", "quantity": 12.0}',NULL);
INSERT INTO "core__audit" VALUES(65,'2026-12-24T20:08:10+00:00','person','create','stock__movements',2,NULL,'{"amount": 1.0, "currency": null, "happened_on": "2026-12-21", "item": 4, "lot": 4, "paid_total": null, "price_basis": null, "reason": "used"}',NULL);
INSERT INTO "core__audit" VALUES(66,'2026-12-24T20:08:10+00:00','person','update','stock__lots',4,'{"quantity": 4.0}','{"quantity": 3.0}',NULL);
INSERT INTO "core__audit" VALUES(67,'2026-12-24T20:08:10+00:00','person','update','stock__items',4,'{"quantity": 4.0}','{"quantity": 3.0}',NULL);
INSERT INTO "core__audit" VALUES(68,'2026-12-24T20:08:10+00:00','person','create','stock__movements',3,NULL,'{"amount": 2.0, "currency": "GBP", "happened_on": "2026-12-23", "item": 5, "lot": 5, "paid_total": 330, "price": 165, "price_basis": "each", "reason": "bought"}',NULL);
INSERT INTO "core__audit" VALUES(69,'2026-12-24T20:08:10+00:00','person','update','stock__lots',5,'{"quantity": 0}','{"quantity": 2.0}',NULL);
INSERT INTO "core__audit" VALUES(70,'2026-12-24T20:08:10+00:00','person','update','stock__items',5,'{"expires": null, "quantity": 0.0}','{"expires": "2026-12-30", "quantity": 2.0}',NULL);
INSERT INTO "core__audit" VALUES(71,'2026-12-24T20:08:10+00:00','person','create','medical__kits',1,NULL,'{"kept": "home", "last_checked": "2026-12-04", "name": "Small first aid kit", "place": 4}',NULL);
INSERT INTO "core__audit" VALUES(72,'2026-12-24T20:08:10+00:00','person','create','medical__kit_checks',1,NULL,'{"checked_by": 1, "checked_on": "2026-12-04", "kit": 1, "notes": "Checked supplies; next check date not chosen yet."}',NULL);
INSERT INTO "core__audit" VALUES(73,'2026-12-24T20:08:10+00:00','person','create','home_layout__exits',1,NULL,'{"floor": "Second floor", "name": "Flat door", "place": 2, "route": "Out of the flat door and down the shared stairs to the street door."}',NULL);
INSERT INTO "core__audit" VALUES(74,'2026-12-24T20:08:10+00:00','person','create','home_layout__meters',1,NULL,'{"how_to_find": "Inside the kitchen cupboard.", "kind": "water", "name": "Flat water meter", "place": 4}',NULL);
INSERT INTO "core__audit" VALUES(75,'2026-12-24T20:08:10+00:00','person','create','vehicles__vehicles',1,NULL,'{"name": "Small car", "notes": "Parked on the street outside the flats.", "registration_due": "2027-04-13"}',NULL);
INSERT INTO "core__audit" VALUES(76,'2026-12-24T20:08:10+00:00','person','create','vehicles__services',1,NULL,'{"last_done": "2026-01-13", "name": "MOT test", "next_due": "2027-01-13", "vehicle": 1}',NULL);
INSERT INTO "core__audit" VALUES(77,'2026-12-24T20:08:10+00:00','person','create','vehicle_running__readings',1,NULL,'{"distance": 70200, "read_at": "2026-12-23T17:00:00", "unit": "mi", "vehicle": 1}',NULL);
INSERT INTO "core__audit" VALUES(78,'2026-12-24T20:08:10+00:00','person','create','vehicle_running__estimates',1,NULL,'{"amount": 5500, "kind": "other", "quoted_on": "2026-12-20", "service": 1}',NULL);
INSERT INTO "core__audit" VALUES(79,'2026-12-24T20:08:10+00:00','person','create','documents__documents',1,NULL,'{"holder": 1, "kind": "property", "name": "Tenancy agreement", "place": 6}',NULL);
INSERT INTO "core__audit" VALUES(80,'2026-12-24T20:08:10+00:00','person','create','documents__documents',2,NULL,'{"holder": 1, "kind": "warranty", "name": "Bicycle warranty", "renew_by": "2027-04-23"}',NULL);
INSERT INTO "core__audit" VALUES(81,'2026-12-24T20:08:10+00:00','person','create','home_care__jobs',1,NULL,'{"kind": "heating_cooling", "name": "Boiler service", "next_due": "2027-02-02", "notes": "The letting agent books the engineer and sends the date.", "place": 6, "who_does_it": 5}',NULL);
INSERT INTO "core__audit" VALUES(82,'2026-12-24T20:08:10+00:00','person','create','home_care__jobs',2,NULL,'{"kind": "heating_cooling", "name": "Bleed the radiators", "who_does_it": 1}',NULL);
INSERT INTO "core__audit" VALUES(83,'2026-12-24T20:08:10+00:00','person','create','lent_out__loans',1,NULL,'{"borrower": 2, "due_back": "2026-12-22", "lent_on": "2026-12-04", "name": "Spare bike pump", "status": "out"}',NULL);
INSERT INTO "core__audit" VALUES(84,'2026-12-24T20:08:10+00:00','person','create','garden__beds',1,NULL,'{"name": "Kitchen windowsill pot", "place": 8}',NULL);
INSERT INTO "core__audit" VALUES(85,'2026-12-24T20:08:10+00:00','person','create','garden__crops',1,NULL,'{"name": "Parsley", "variety": "Example leaf"}',NULL);
INSERT INTO "core__audit" VALUES(86,'2026-12-24T20:08:10+00:00','person','create','garden__plantings',1,NULL,'{"bed": 1, "crop": 1, "name": "Windowsill parsley 2026", "planted_on": "2026-11-19", "quantity": 1}',NULL);
INSERT INTO "core__audit" VALUES(87,'2026-12-24T20:08:10+00:00','person','create','garden__harvests',1,NULL,'{"amount": 1.0, "harvested_on": "2026-12-22", "planting": 1, "unit": "bunches"}',NULL);
INSERT INTO "core__audit" VALUES(88,'2026-12-24T20:08:10+00:00','person','create','garden__jobs',1,NULL,'{"bed": 1, "done": 0, "due_on": "2026-12-30", "title": "Check windowsill pot"}',NULL);
INSERT INTO "core__audit" VALUES(89,'2026-12-24T20:08:10+00:00','person','create','wine__wines',1,NULL,'{"grape": "Ros\u00e9 blend", "name": "Weekend Ros\u00e9", "producer": "Example Vineyard", "region": "Fictional Valley", "vintage": 2024}',NULL);
INSERT INTO "core__audit" VALUES(90,'2026-12-24T20:08:10+00:00','person','create','wine__bottles',1,NULL,'{"bought_on": "2026-12-16", "place": "Kitchen cupboard", "quantity": 1, "wine": 1}',NULL);
INSERT INTO "core__audit" VALUES(91,'2026-12-24T20:08:10+00:00','person','create','wine__tastings',1,NULL,'{"notes": "Light and easy to remember.", "tasted_on": "2026-12-21", "wine": 1}',NULL);
INSERT INTO "core__audit" VALUES(92,'2026-12-24T20:08:10+00:00','person','create','utilities__services',1,NULL,'{"account_last4": "\u2022\u2022\u2022\u20220103", "fault_contact": 8, "kind": "water", "meter": 1, "name": "Flat water", "provider": 7}',NULL);
INSERT INTO "core__audit" VALUES(93,'2026-12-24T20:08:10+00:00','person','create','bills_insurance__commitments',1,NULL,'{"amount": 18500, "category": "vehicle", "covers": "Example vehicle cover description; check the policy for exclusions", "frequency": "yearly", "kind": "policy", "name": "Family car insurance", "next_due": "2027-01-11", "reference_last4": "\u2022\u2022\u2022\u20226639", "vehicle": 1}',NULL);
INSERT INTO "core__audit" VALUES(94,'2026-12-24T20:08:10+00:00','person','create','readiness__answers',1,NULL,'{"answer": "not_yet", "answered_on": "2026-12-24", "note": "Choose a local warning source.", "prompt": "storm-storm-alerts", "review_on": "2027-01-23"}',NULL);
INSERT INTO "core__audit" VALUES(95,'2026-12-24T20:08:10+00:00','person','create','readiness__answers',2,NULL,'{"answer": "not_yet", "answered_on": "2026-12-20", "note": "Chris is the contact, but his phone number still needs adding.", "prompt": "leaving-contact-away", "review_on": "2027-01-19"}',NULL);
INSERT INTO "core__audit" VALUES(96,'2026-12-24T20:08:10+00:00','person','create','readiness__drill_runs',1,NULL,'{"practised_on": "2026-12-23", "review_on": "2027-12-23", "scenario": "bedroom-fire-night", "scenario_version": 1, "started_on": "2026-12-23", "status": "practised"}',NULL);
INSERT INTO "core__audit" VALUES(97,'2026-12-24T20:08:10+00:00','person','create','routines__routines',1,NULL,'{"first_due": "2026-12-25", "name": "Water the windowsill herbs", "next_due": "2026-12-25", "paused": 0, "place": 8, "repeat_count": 3, "repeat_unit": "days"}',NULL);
INSERT INTO "core__audit" VALUES(98,'2026-12-24T20:08:10+00:00','person','create','routines__routines',2,NULL,'{"name": "Defrost the freezer", "paused": 0, "place": 1}',NULL);
CREATE TABLE core__helper_allowances (
    id INTEGER PRIMARY KEY,
    helper_id INTEGER NOT NULL REFERENCES core__helpers(id),
    day TEXT NOT NULL,
    extra INTEGER NOT NULL CHECK (extra > 0),
    granted_at TEXT NOT NULL,
    granted_by TEXT NOT NULL
);
CREATE TABLE "core__helper_batches" (
    id INTEGER PRIMARY KEY,
    kind TEXT NOT NULL DEFAULT 'helper' CHECK (kind IN ('helper', 'import')),
    helper_id INTEGER REFERENCES core__helpers(id),
    source_name TEXT,
    request_key TEXT NOT NULL,
    body_hash TEXT NOT NULL,
    why TEXT NOT NULL,
    created_at TEXT NOT NULL, receipt_json TEXT, finished_at TEXT, repeat_ok_json TEXT,
    UNIQUE (helper_id, request_key),
    CHECK ((kind = 'helper' AND helper_id IS NOT NULL AND source_name IS NULL)
        OR (kind = 'import' AND helper_id IS NULL AND source_name IS NOT NULL))
);
CREATE TABLE core__helpers (
    id INTEGER PRIMARY KEY,
    key_id TEXT NOT NULL UNIQUE,
    slug TEXT NOT NULL UNIQUE,
    name TEXT NOT NULL,
    access TEXT NOT NULL CHECK (access IN ('read', 'suggest')),
    modules TEXT NOT NULL DEFAULT '[]',
    created_at TEXT NOT NULL,
    last_used_at TEXT,
    revoked_at TEXT
, rotated_at TEXT, key_pending_at TEXT, key_generation INTEGER NOT NULL DEFAULT 0);
CREATE TABLE core__migrations (
    track TEXT NOT NULL,
    number INTEGER NOT NULL,
    name TEXT NOT NULL,
    checksum TEXT NOT NULL,
    applied_at TEXT NOT NULL,
    PRIMARY KEY (track, number)
);
INSERT INTO "core__migrations" VALUES('core',1,'core_tables','90a6691d253f366c93e37ce1b75f13dba6d49584fac67ac42f7226d5a5f4bbe1','2026-12-24T20:08:09+00:00');
INSERT INTO "core__migrations" VALUES('core',2,'audit_history','6c6e5ed62bcfeeec1e75bdb39c15cef5316c2383a5a1aec82592076c3858a173','2026-12-24T20:08:09+00:00');
INSERT INTO "core__migrations" VALUES('core',3,'helpers','40ed1ab7689e2ca1a21918553045ea5bd62688afbae551764bff98e2890c1fc8','2026-12-24T20:08:09+00:00');
INSERT INTO "core__migrations" VALUES('core',4,'import_batches','7dcd2d51cf388a4c083a6312e22f41cdf4aad75fd9951b5fc3002ae757097fcc','2026-12-24T20:08:09+00:00');
INSERT INTO "core__migrations" VALUES('core',5,'helper_key_rotation','a89e024aa663e01707b3e7d9db0e2639bf7861ccdb88344ec51fc1f9462eb98e','2026-12-24T20:08:09+00:00');
INSERT INTO "core__migrations" VALUES('core',6,'proposal_source_lines','f1fae15d7dc63032028c3867d8620600f254fcc0eca5a137414eadfe160ebf03','2026-12-24T20:08:09+00:00');
INSERT INTO "core__migrations" VALUES('core',7,'sync_identity','33fed08686d953047eb52d618acb0b5866175a2aea9d7e8fedcfdbd0321243f0','2026-12-24T20:08:09+00:00');
INSERT INTO "core__migrations" VALUES('core',8,'helper_daily_allowance','c42ed8bf0348accd1178caa2ee66136c324281cd2de64909e50270f54f2491bc','2026-12-24T20:08:09+00:00');
INSERT INTO "core__migrations" VALUES('core',9,'receipt_lines_and_repeats','9f29bcf5793fc8051d55d80d73b38505bde573113b00c3cb7580f78dfca6779a','2026-12-24T20:08:09+00:00');
INSERT INTO "core__migrations" VALUES('core',10,'reminder_moves','62a37e205ce06b46c32dae5fce8dc71238570f27abbc3cd7bb88c5c1f7ed4ab6','2026-12-24T20:08:09+00:00');
INSERT INTO "core__migrations" VALUES('core',11,'sharing_choices','fbb9611e9718141ee7221f6ceb7f7102f4eced41726f2d4be7eb7ecb89b69495','2026-12-24T20:08:09+00:00');
INSERT INTO "core__migrations" VALUES('core',12,'page_layouts','213dd805cb546d5622c04367f3e3e6c55e0a0732436a38620b7a3eab5cc94493','2026-12-24T20:08:09+00:00');
INSERT INTO "core__migrations" VALUES('core',13,'my_views','03b2513ef2b5bb88e8e28e1932d51d1dbc13b132eab7f1e19a91c878d59b6d85','2026-12-24T20:08:09+00:00');
INSERT INTO "core__migrations" VALUES('people',1,'first_tables','8a1068c9acc757d8eb54ef7683f899752093e3103503b25f5f99cda5fe28a052','2026-12-24T20:08:09+00:00');
INSERT INTO "core__migrations" VALUES('stock',1,'first_tables','14f0e017a4fa8391a1e206a667ab1f25b5a1d1ba044dc9e09baf05beda8c879c','2026-12-24T20:08:09+00:00');
INSERT INTO "core__migrations" VALUES('stock',2,'stock_in_and_out','44151527841e9680fa4d14e0c550dfd9c2365d8d9b0e195a9dd26e27081bd44d','2026-12-24T20:08:09+00:00');
INSERT INTO "core__migrations" VALUES('stock',3,'drinking_water','54a31d8fe1b0533ec5e9119176c753fb2e1f759bf5e858e290fca091059f8b4d','2026-12-24T20:08:09+00:00');
INSERT INTO "core__migrations" VALUES('stock',4,'places_inside_places','dc69648a82c766e7a1d39fc4ddf3578836e4bf4eb4948a36e01ebe7242224658','2026-12-24T20:08:09+00:00');
INSERT INTO "core__migrations" VALUES('stock',5,'batches','74d5f779363b2e03105b58bd78e6c582e37fa5603d414c9124e5c1b15cbf0396','2026-12-24T20:08:09+00:00');
INSERT INTO "core__migrations" VALUES('stock',6,'connections_between_places','fc114b65c122c877219ef016a336a00b782d668a11e857f9a493ae263de649a4','2026-12-24T20:08:09+00:00');
INSERT INTO "core__migrations" VALUES('stock',7,'way_out_sketch_facts','379958f3ee2e466f9d7960acb7aaf7709b138d22bac87ebbfa2d106d4c16c290','2026-12-24T20:08:09+00:00');
INSERT INTO "core__migrations" VALUES('stock',8,'purchase_prices','4f515991cac39158b0d47ec4c6adf533d890ab754cf90befacbe9ae5bc56009e','2026-12-24T20:08:09+00:00');
INSERT INTO "core__migrations" VALUES('stock',9,'money_back','e8f9af135ec8bb46d19a4c1a6f1fe037468427ba00b1ab034d7bca885c764dc9','2026-12-24T20:08:09+00:00');
INSERT INTO "core__migrations" VALUES('vehicles',1,'first_tables','1fbb274be067463ce3c1829dc71cabff26812a10d3f8ffdbd6fe18e659293542','2026-12-24T20:08:09+00:00');
INSERT INTO "core__migrations" VALUES('bills_insurance',1,'initial','d5edb81bd543b8ad0c5bbf85fe789ec466bb25e0e9c34e8c2da76b1f4f4b24cd','2026-12-24T20:08:09+00:00');
INSERT INTO "core__migrations" VALUES('bills_insurance',2,'last_four_digits','cbca79bb254ffac2899dc42b427c36ec25d01ce37657f9212a07e93eaa8e28ba','2026-12-24T20:08:09+00:00');
INSERT INTO "core__migrations" VALUES('documents',1,'first_tables','5a1474ba8ac58d100f057dfe726acc022cdf3bad86fcb66cc3d9f72fb6b33a03','2026-12-24T20:08:09+00:00');
INSERT INTO "core__migrations" VALUES('documents',2,'copies_also_kept','363eed3a028579c4c9d6c0be3ff503820f7ae476ee7ef736bb86fca995721f25','2026-12-24T20:08:09+00:00');
INSERT INTO "core__migrations" VALUES('garden',1,'first_tables','e113474cab6a73ef5468b6cd273c90d40c54f9024bd088ae82f445e0b755e3d9','2026-12-24T20:08:09+00:00');
INSERT INTO "core__migrations" VALUES('garden',2,'done_on','21683f883d6442a8ef171081054645c61f0de802ffac650bd5febd03c381137b','2026-12-24T20:08:09+00:00');
INSERT INTO "core__migrations" VALUES('home_care',1,'first_tables','2402ccd888b4731856affe6f78820a69b49117c78e7f7a8cc28b1d3f526f9c08','2026-12-24T20:08:09+00:00');
INSERT INTO "core__migrations" VALUES('home_care',2,'repeat_choice','06d7e0783b0147d6c8fadacfc6c59e50c9f5fa0a5d61f924a847b43d9ef2653a','2026-12-24T20:08:09+00:00');
INSERT INTO "core__migrations" VALUES('home_layout',1,'first_tables','63f91a407ad2cd0392705cf5299849869b9b4258999b9133b1de5024822d0f58','2026-12-24T20:08:09+00:00');
INSERT INTO "core__migrations" VALUES('home_layout',2,'private_access_details','62884d547edc152839ffc812e0612b3366904db873c98803e4d20429673134c2','2026-12-24T20:08:09+00:00');
INSERT INTO "core__migrations" VALUES('home_layout',3,'who_to_ask_instead_of_codes','8904f3bf37662ad581c01eb4147a8ab7eab26e4eb2d35f62278dff141ef38a2a','2026-12-24T20:08:09+00:00');
INSERT INTO "core__migrations" VALUES('lent_out',1,'first_tables','198c2b9507175df7dfa314b587201fda77e857b6d4767a2f0ea2c7c2322cddb0','2026-12-24T20:08:09+00:00');
INSERT INTO "core__migrations" VALUES('medical',1,'first_tables','a506430e78ad19b54883852a5dc1e3089ceb56371e5a1011b055e53025daffb1','2026-12-24T20:08:09+00:00');
INSERT INTO "core__migrations" VALUES('medical',2,'where_kits_are_kept','b3a80d483126f678394b2dc34d4f182f2b63ea0e854b846316e095452ecd2f1a','2026-12-24T20:08:09+00:00');
INSERT INTO "core__migrations" VALUES('medicine_doses',1,'initial','faf387dc367c4bf5ec1ab24182b06360efd982dcfab3c6def6a5abe58b0785cf','2026-12-24T20:08:09+00:00');
INSERT INTO "core__migrations" VALUES('money',1,'initial','5993174e6a945012757f71999ea6aefd5c230093ef9c381716cd615acd3eb2ad','2026-12-24T20:08:09+00:00');
INSERT INTO "core__migrations" VALUES('money',2,'bank_file_layouts','09fe5e07ed77612feb7c94259240eb62a7ced3ca6ac83922d747776fdf52625e','2026-12-24T20:08:09+00:00');
INSERT INTO "core__migrations" VALUES('pets',1,'first_tables','e93cc29bf8602b4d8c6622105d7a9ea93c3035def2dcf538d1ca2b56d18e4bd0','2026-12-24T20:08:09+00:00');
INSERT INTO "core__migrations" VALUES('pet_feeding',1,'initial','751d61e43f4169a0f75ab15f6307b0073eb51b3b2dd4b63482151ed013bc9c8c','2026-12-24T20:08:09+00:00');
INSERT INTO "core__migrations" VALUES('pet_feeding',2,'weeks_checked_complete','0345c864ae7250e2190c6eeecf9f031c2349b62cfdf9f7e0cd1435e60dfc6921','2026-12-24T20:08:09+00:00');
INSERT INTO "core__migrations" VALUES('readiness',1,'first_tables','7c17a473095110fcb3651257f936156f2e1a7722dcb4e3ce048a8882a29b5452','2026-12-24T20:08:09+00:00');
INSERT INTO "core__migrations" VALUES('readiness',2,'drill_runs','97be34827d85596b5d388feffd943a4aae3b6fdc219b1a35009537a9f18930b8','2026-12-24T20:08:09+00:00');
INSERT INTO "core__migrations" VALUES('routines',1,'first_tables','772c30e6742afbb76e08ec4729b21ce29b9f5c16417d2638860951a748b44f34','2026-12-24T20:08:09+00:00');
INSERT INTO "core__migrations" VALUES('utilities',1,'initial','54d6d071e00347965d1850938ca909d3681ee4cf7879c41be4f259fc06ae438f','2026-12-24T20:08:09+00:00');
INSERT INTO "core__migrations" VALUES('utilities',2,'last_four_digits','d646555bcae95ca953799894527a6f211b087715d635adc55468035854ac551a','2026-12-24T20:08:09+00:00');
INSERT INTO "core__migrations" VALUES('vehicle_running',1,'update_tables','d24121d2bcfbb48a97dc7b12edca4793aff3f9fd1a0b88b7eca9e900016da938','2026-12-24T20:08:09+00:00');
INSERT INTO "core__migrations" VALUES('wine',1,'first_tables','610b47af3338c6b9f996e647ebb49e391050dda391a7a7e6ebfdc659f62858e3','2026-12-24T20:08:09+00:00');
CREATE TABLE core__modules (
    name TEXT PRIMARY KEY,
    version TEXT NOT NULL,
    enabled INTEGER NOT NULL DEFAULT 1,
    first_seen_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);
INSERT INTO "core__modules" VALUES('people','1.0.0',1,'2026-12-24T20:08:10+00:00','2026-12-24T20:08:10+00:00');
INSERT INTO "core__modules" VALUES('stock','1.0.0',1,'2026-12-24T20:08:10+00:00','2026-12-24T20:08:10+00:00');
INSERT INTO "core__modules" VALUES('vehicles','1.0.0',1,'2026-12-24T20:08:10+00:00','2026-12-24T20:08:10+00:00');
INSERT INTO "core__modules" VALUES('bills_insurance','1.0.0',1,'2026-12-24T20:08:10+00:00','2026-12-24T20:08:10+00:00');
INSERT INTO "core__modules" VALUES('documents','1.0.0',1,'2026-12-24T20:08:10+00:00','2026-12-24T20:08:10+00:00');
INSERT INTO "core__modules" VALUES('garden','1.1.0',1,'2026-12-24T20:08:10+00:00','2026-12-24T20:08:10+00:00');
INSERT INTO "core__modules" VALUES('home_care','1.1.0',1,'2026-12-24T20:08:10+00:00','2026-12-24T20:08:10+00:00');
INSERT INTO "core__modules" VALUES('home_layout','1.1.0',1,'2026-12-24T20:08:10+00:00','2026-12-24T20:08:10+00:00');
INSERT INTO "core__modules" VALUES('lent_out','1.0.0',1,'2026-12-24T20:08:10+00:00','2026-12-24T20:08:10+00:00');
INSERT INTO "core__modules" VALUES('medical','1.0.0',1,'2026-12-24T20:08:10+00:00','2026-12-24T20:08:10+00:00');
INSERT INTO "core__modules" VALUES('medicine_doses','1.0.0',0,'2026-12-24T20:08:10+00:00','2026-12-24T20:08:10+00:00');
INSERT INTO "core__modules" VALUES('money','1.0.0',0,'2026-12-24T20:08:10+00:00','2026-12-24T20:08:10+00:00');
INSERT INTO "core__modules" VALUES('pets','1.0.0',0,'2026-12-24T20:08:10+00:00','2026-12-24T20:08:10+00:00');
INSERT INTO "core__modules" VALUES('pet_feeding','1.0.0',0,'2026-12-24T20:08:10+00:00','2026-12-24T20:08:10+00:00');
INSERT INTO "core__modules" VALUES('readiness','1.1.0',1,'2026-12-24T20:08:10+00:00','2026-12-24T20:08:10+00:00');
INSERT INTO "core__modules" VALUES('routines','1.0.0',1,'2026-12-24T20:08:10+00:00','2026-12-24T20:08:10+00:00');
INSERT INTO "core__modules" VALUES('utilities','1.1.0',1,'2026-12-24T20:08:10+00:00','2026-12-24T20:08:10+00:00');
INSERT INTO "core__modules" VALUES('vehicle_running','1.0.0',1,'2026-12-24T20:08:10+00:00','2026-12-24T20:08:10+00:00');
INSERT INTO "core__modules" VALUES('wine','1.0.0',1,'2026-12-24T20:08:10+00:00','2026-12-24T20:08:10+00:00');
CREATE TABLE core__page_layouts (
    page_kind TEXT NOT NULL,
    card_key TEXT NOT NULL,
    position INTEGER NOT NULL,
    hidden INTEGER NOT NULL DEFAULT 0 CHECK (hidden IN (0, 1)),
    width INTEGER CHECK (width IS NULL OR width IN (1, 2, 3)),
    updated_at TEXT NOT NULL,
    PRIMARY KEY (page_kind, card_key)
);
CREATE TABLE "core__proposals" (
    id INTEGER PRIMARY KEY,
    batch_id INTEGER NOT NULL REFERENCES "core__helper_batches"(id),
    position INTEGER NOT NULL,
    table_name TEXT NOT NULL,
    values_json TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'pending' CHECK (status IN ('pending', 'accepted', 'rejected')),
    record_id INTEGER,
    reason TEXT,
    created_at TEXT NOT NULL,
    decided_at TEXT,
    source_row INTEGER
, source_json TEXT, entry_kind TEXT NOT NULL DEFAULT 'record'
    CHECK (entry_kind IN ('record', 'receipt_line')));
CREATE TABLE core__reminder_moves (
    id INTEGER PRIMARY KEY,
    source_table TEXT NOT NULL,
    source_id INTEGER NOT NULL,
    source_global_id TEXT,
    target_table TEXT NOT NULL,
    target_id INTEGER,
    target_global_id TEXT,
    state TEXT NOT NULL CHECK (state IN ('moved', 'returned', 'kept')),
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    UNIQUE (source_table, source_id)
);
CREATE TABLE core__settings (
    key TEXT PRIMARY KEY,
    value TEXT NOT NULL,
    updated_at TEXT NOT NULL
);
INSERT INTO "core__settings" VALUES('household.pets','0','2026-12-24T20:08:10+00:00');
INSERT INTO "core__settings" VALUES('household.country','"United Kingdom"','2026-12-24T20:08:10+00:00');
INSERT INTO "core__settings" VALUES('household.region','"England"','2026-12-24T20:08:10+00:00');
INSERT INTO "core__settings" VALUES('household.home_type','"apartment"','2026-12-24T20:08:10+00:00');
INSERT INTO "core__settings" VALUES('household.storeys','1','2026-12-24T20:08:10+00:00');
INSERT INTO "core__settings" VALUES('household.mobility_needs','false','2026-12-24T20:08:10+00:00');
INSERT INTO "core__settings" VALUES('household.hazards','["flood", "snow", "storm"]','2026-12-24T20:08:10+00:00');
INSERT INTO "core__settings" VALUES('backups.second_copy','false','2026-12-24T20:08:10+00:00');
INSERT INTO "core__settings" VALUES('setup.done','true','2026-12-24T20:08:10+00:00');
CREATE TABLE core__sharing_choices (
    table_name TEXT NOT NULL,
    column_name TEXT NOT NULL DEFAULT '',
    choice TEXT NOT NULL CHECK (choice IN ('local', 'shared_not_private', 'kinds', 'shared')),
    updated_at TEXT NOT NULL,
    PRIMARY KEY (table_name, column_name)
);
CREATE TABLE core__sync_changes (
    seq INTEGER PRIMARY KEY AUTOINCREMENT,
    epoch INTEGER NOT NULL,
    operation_id TEXT NOT NULL,
    action TEXT NOT NULL CHECK (action IN ('create', 'update', 'delete', 'restore', 'link', 'unlink')),
    table_name TEXT NOT NULL,
    global_id TEXT NOT NULL,
    target_id TEXT NOT NULL DEFAULT '',
    base_revision INTEGER NOT NULL,
    revision INTEGER NOT NULL,
    columns TEXT NOT NULL DEFAULT '[]',
    patch TEXT NOT NULL DEFAULT '{}',
    withheld TEXT NOT NULL DEFAULT '[]',
    effect INTEGER NOT NULL DEFAULT 0,
    exchange_schema INTEGER NOT NULL,
    at TEXT NOT NULL,
    UNIQUE (operation_id, table_name, global_id, target_id)
);
INSERT INTO "core__sync_changes" VALUES(1,1,'fa5d7462103eb0ff965917e5f378d40b','create','people__people','ef62a53b-8a9a-4e7e-b17e-b25fdc75df46','',0,1,'["lives_here", "name"]','{"address": null, "birthday": null, "email": null, "lives_here": 1, "name": "Sam Taylor", "notes": null, "other_phone": null, "phone": null, "relationship": null}','[]',0,1,'2026-12-24T20:08:10+00:00');
INSERT INTO "core__sync_changes" VALUES(2,1,'e92b44ea274872da4294e9a76ac0a249','update','people__people','ef62a53b-8a9a-4e7e-b17e-b25fdc75df46','',1,2,'["birthday", "email", "notes", "phone", "relationship"]','{"birthday": "1993-07-25", "email": "sam.taylor@example.com", "notes": "Works at Initech. In the office on Tuesdays and Thursdays, at home otherwise.", "phone": "07700 900123", "relationship": "other"}','[]',0,1,'2026-12-24T20:08:10+00:00');
INSERT INTO "core__sync_changes" VALUES(3,1,'4facc798a4aae2a1cf3aed1fc2905553','create','people__people','3e17cee6-e7c7-4919-8ef9-e5f00f17641b','',0,1,'["address", "lives_here", "name", "notes", "relationship"]','{"address": "Leeds", "birthday": null, "email": null, "lives_here": 0, "name": "Chris Taylor", "notes": "Sam''s brother. Number still to add.", "other_phone": null, "phone": null, "relationship": "family"}','[]',0,1,'2026-12-24T20:08:10+00:00');
INSERT INTO "core__sync_changes" VALUES(4,1,'64a0bf819b6d8ad7a8c30d1b5672ad32','create','people__people','232954b3-f4ae-487e-a743-596cd57da16f','',0,1,'["email", "lives_here", "name", "notes", "phone", "relationship"]','{"address": null, "birthday": null, "email": "priya.shah@example.com", "lives_here": 0, "name": "Priya Shah", "notes": "Lives two streets away. Has a spare key.", "other_phone": null, "phone": "07700 900456", "relationship": "friend"}','[]',0,1,'2026-12-24T20:08:10+00:00');
INSERT INTO "core__sync_changes" VALUES(5,1,'1241e87b8067f3fb28bafd8e35bbbc7b','create','people__people','dfccad67-c145-414e-8518-edc0aa674a92','',0,1,'["address", "lives_here", "name", "phone", "relationship"]','{"address": "Flat 4, downstairs", "birthday": null, "email": null, "lives_here": 0, "name": "Mr Okafor", "notes": null, "other_phone": null, "phone": "020 7946 0123", "relationship": "neighbour"}','[]',0,1,'2026-12-24T20:08:10+00:00');
INSERT INTO "core__sync_changes" VALUES(6,1,'d5a4018d52f4302d1503944717d6ba94','create','people__people','dcaadea7-894a-4833-8930-51f9a8da308e','',0,1,'["lives_here", "name", "notes", "phone", "relationship"]','{"address": null, "birthday": null, "email": null, "lives_here": 0, "name": "Northgate Lettings", "notes": "Landlord''s agent. Emergency repairs line, day or night.", "other_phone": null, "phone": "0161 496 0000", "relationship": "professional"}','[]',0,1,'2026-12-24T20:08:10+00:00');
INSERT INTO "core__sync_changes" VALUES(7,1,'d89dc4a0b5bd9e429ada04ed08319d49','create','people__people','0d36ed67-b2e9-4a58-9bc1-a94f0f0ad228','',0,1,'["lives_here", "name", "notes", "phone", "relationship"]','{"address": null, "birthday": null, "email": null, "lives_here": 0, "name": "Initech", "notes": "Sam''s work.", "other_phone": null, "phone": "0161 496 0500", "relationship": "professional"}','[]',0,1,'2026-12-24T20:08:10+00:00');
INSERT INTO "core__sync_changes" VALUES(8,1,'5a38a681e64ba48678041a9cd8acecb5','create','people__people','e0220f1e-6a04-40b3-ae0c-edb825e30e3a','',0,1,'["lives_here", "name", "phone"]','{"address": null, "birthday": null, "email": null, "lives_here": 0, "name": "Example Water UK", "notes": null, "other_phone": null, "phone": "07700 900790", "relationship": null}','[]',0,1,'2026-12-24T20:08:10+00:00');
INSERT INTO "core__sync_changes" VALUES(9,1,'3167acb2dbd5595c4e8c19db49bf7d3e','create','people__people','001f458c-2f6d-4629-8fe8-1b21ee540e89','',0,1,'["lives_here", "name", "phone"]','{"address": null, "birthday": null, "email": null, "lives_here": 0, "name": "Example Water Faults UK", "notes": null, "other_phone": null, "phone": "07700 900791", "relationship": null}','[]',0,1,'2026-12-24T20:08:10+00:00');
INSERT INTO "core__sync_changes" VALUES(10,1,'19ce1d59fe7ec1851e0a3fe0c6df7573','create','people__roles','92866af7-c999-42eb-a873-29083e4a090d','',0,1,'["person", "priority", "role"]','{"notes": null, "person": "3e17cee6-e7c7-4919-8ef9-e5f00f17641b", "priority": 1, "role": "emergency_contact"}','[]',0,1,'2026-12-24T20:08:10+00:00');
INSERT INTO "core__sync_changes" VALUES(11,1,'b60ec6161ae1d6d87adc842affa7a3c8','create','people__roles','f83667a2-e164-427b-a8d7-ee0cb4506d74','',0,1,'["person", "priority", "role"]','{"notes": null, "person": "232954b3-f4ae-487e-a743-596cd57da16f", "priority": 2, "role": "key_holder"}','[]',0,1,'2026-12-24T20:08:10+00:00');
INSERT INTO "core__sync_changes" VALUES(12,1,'24de0ede69299983bd36464f792253a6','create','people__roles','322c48cb-ff6f-47d0-a028-cd6439d55c61','',0,1,'["person", "priority", "role"]','{"notes": null, "person": "dfccad67-c145-414e-8518-edc0aa674a92", "priority": 3, "role": "neighbour"}','[]',0,1,'2026-12-24T20:08:10+00:00');
INSERT INTO "core__sync_changes" VALUES(13,1,'17d647537c9c773b539bc89abdc8e4c5','create','people__roles','a7486001-7a69-4cf2-88f0-86cf3378c5b9','',0,1,'["notes", "person", "priority", "role"]','{"notes": "Landlord: leaks, heating, broken locks.", "person": "dcaadea7-894a-4833-8930-51f9a8da308e", "priority": 4, "role": "other"}','[]',0,1,'2026-12-24T20:08:10+00:00');
INSERT INTO "core__sync_changes" VALUES(14,1,'8830a79a1fef30a830abf084f6cf26ed','create','people__roles','31c60925-6e2b-42ed-9940-4035234c2949','',0,1,'["person", "priority", "role"]','{"notes": null, "person": "0d36ed67-b2e9-4a58-9bc1-a94f0f0ad228", "priority": 5, "role": "workplace"}','[]',0,1,'2026-12-24T20:08:10+00:00');
INSERT INTO "core__sync_changes" VALUES(15,1,'babcc9637a446235047e5d8fba911549','create','stock__places','9c6a1a79-38c9-4489-a170-1b2af99af5c7','',0,1,'["name"]','{"floor": null, "inside": null, "name": "Kitchen", "notes": null, "sleeping": null, "window_exit": null}','[]',0,1,'2026-12-24T20:08:10+00:00');
INSERT INTO "core__sync_changes" VALUES(16,1,'e2d5d2cddff6c9cd8ecfbba214222470','create','stock__places','ec946136-ba38-4610-b1f6-ebe6ba928591','',0,1,'["name"]','{"floor": null, "inside": null, "name": "Hall", "notes": null, "sleeping": null, "window_exit": null}','[]',0,1,'2026-12-24T20:08:10+00:00');
INSERT INTO "core__sync_changes" VALUES(17,1,'deeabba415bc6a273ff64a512c00b740','create','stock__places','5aba11a8-d557-4720-905e-941cc083adc9','',0,1,'["name"]','{"floor": null, "inside": null, "name": "Outside", "notes": null, "sleeping": null, "window_exit": null}','[]',0,1,'2026-12-24T20:08:10+00:00');
INSERT INTO "core__sync_changes" VALUES(18,1,'8b32d8784a20ed9f859dc33dcca36772','create','stock__places','612c57d4-49ac-4e45-a31e-749b0c600319','',0,1,'["inside", "name"]','{"floor": null, "inside": "9c6a1a79-38c9-4489-a170-1b2af99af5c7", "name": "Kitchen cupboard", "notes": null, "sleeping": null, "window_exit": null}','[]',0,1,'2026-12-24T20:08:10+00:00');
INSERT INTO "core__sync_changes" VALUES(19,1,'7d40c743e8e8418290bd64703e388e88','create','stock__places','211ebadc-02eb-474a-aed0-a431d2b4e4f7','',0,1,'["inside", "name"]','{"floor": null, "inside": "9c6a1a79-38c9-4489-a170-1b2af99af5c7", "name": "Under the sink", "notes": null, "sleeping": null, "window_exit": null}','[]',0,1,'2026-12-24T20:08:10+00:00');
INSERT INTO "core__sync_changes" VALUES(20,1,'1ca1923ff1ff7b2b420d6f20bcefbdf6','create','stock__places','3311589e-bf75-40da-8415-c195b403546f','',0,1,'["inside", "name", "notes"]','{"floor": null, "inside": "ec946136-ba38-4610-b1f6-ebe6ba928591", "name": "Hall cupboard", "notes": "Next to the boiler.", "sleeping": null, "window_exit": null}','[]',0,1,'2026-12-24T20:08:10+00:00');
INSERT INTO "core__sync_changes" VALUES(21,1,'a0952023d5397bd807535ab88c5453ea','create','stock__places','13a9f718-b446-47df-a635-66d9afcc3f83','',0,1,'["inside", "name"]','{"floor": null, "inside": "5aba11a8-d557-4720-905e-941cc083adc9", "name": "Bike shed", "notes": null, "sleeping": null, "window_exit": null}','[]',0,1,'2026-12-24T20:08:10+00:00');
INSERT INTO "core__sync_changes" VALUES(22,1,'09d61238e56c724ae42fa8e734653201','create','stock__places','b634951f-91a2-45be-b495-4376d546dee5','',0,1,'["inside", "name"]','{"floor": null, "inside": "9c6a1a79-38c9-4489-a170-1b2af99af5c7", "name": "Windowsill", "notes": null, "sleeping": null, "window_exit": null}','[]',0,1,'2026-12-24T20:08:10+00:00');
INSERT INTO "core__sync_changes" VALUES(23,1,'58412ebd45a949b61fd09e0ce1381ec7','create','stock__connections','2d3029cc-da21-4998-8b2c-141437533a71','',0,1,'["connects_to", "kind", "place"]','{"connects_to": "9c6a1a79-38c9-4489-a170-1b2af99af5c7", "destination": null, "kind": "door", "notes": null, "place": "ec946136-ba38-4610-b1f6-ebe6ba928591"}','[]',0,1,'2026-12-24T20:08:10+00:00');
INSERT INTO "core__sync_changes" VALUES(24,1,'5829ee17c87ef7e67fbfc46b91020a61','create','stock__connections','895db748-9088-4945-95cd-f3115976377d','',0,1,'["connects_to", "kind", "notes", "place"]','{"connects_to": "5aba11a8-d557-4720-905e-941cc083adc9", "destination": null, "kind": "outside_door", "notes": "Front door.", "place": "ec946136-ba38-4610-b1f6-ebe6ba928591"}','[]',0,1,'2026-12-24T20:08:10+00:00');
INSERT INTO "core__sync_changes" VALUES(25,1,'2767f2cd51bfe4b82e9fd07262b306ab','create','stock__items','c55adf5a-3783-407a-b0b2-66a7f56f977b','',0,1,'["category", "drinking", "minimum", "name", "quantity", "unit"]','{"category": "water", "drinking": 1, "expires": null, "minimum": 9.0, "name": "Bottled water (6 x 2 L)", "notes": null, "place": null, "quantity": 0.0, "unit": "litres"}','[]',0,1,'2026-12-24T20:08:10+00:00');
INSERT INTO "core__sync_changes" VALUES(26,1,'2767f2cd51bfe4b82e9fd07262b306ab','create','stock__lots','1458ee0b-0ee6-4829-906e-db1358a8d0bb','',0,1,'["expires", "item", "place", "quantity"]','{"expires": "2027-08-21", "item": "c55adf5a-3783-407a-b0b2-66a7f56f977b", "notes": null, "place": "3311589e-bf75-40da-8415-c195b403546f", "quantity": 0.0}','[]',0,1,'2026-12-24T20:08:10+00:00');
INSERT INTO "core__sync_changes" VALUES(27,1,'709398dd99ba6f9145074dd1bc152668','create','stock__items','e2818b09-f9f9-4a1d-b7a9-ace75c53e3f3','',0,1,'["category", "drinking", "name", "notes", "quantity", "unit"]','{"category": "water", "drinking": 0, "expires": null, "minimum": null, "name": "Distilled water (for the iron)", "notes": "For the steam iron. Not for drinking.", "place": null, "quantity": 1.0, "unit": "litres"}','[]',0,1,'2026-12-24T20:08:10+00:00');
INSERT INTO "core__sync_changes" VALUES(28,1,'709398dd99ba6f9145074dd1bc152668','create','stock__lots','56122678-6abc-4358-984c-7a5c6a01e6a9','',0,1,'["item", "place", "quantity"]','{"expires": null, "item": "e2818b09-f9f9-4a1d-b7a9-ace75c53e3f3", "notes": null, "place": "211ebadc-02eb-474a-aed0-a431d2b4e4f7", "quantity": 1.0}','[]',0,1,'2026-12-24T20:08:10+00:00');
INSERT INTO "core__sync_changes" VALUES(29,1,'49a7c8f45541decf253d8142b679a442','create','stock__items','5f9aa22c-d7bd-466b-9ef9-b224247163e4','',0,1,'["category", "expires", "minimum", "name", "quantity", "unit"]','{"category": "pantry", "drinking": null, "expires": "2027-06-22", "minimum": 2.0, "name": "Gluten-free pasta", "notes": null, "place": null, "quantity": 2.0, "unit": "packs"}','[]',0,1,'2026-12-24T20:08:10+00:00');
INSERT INTO "core__sync_changes" VALUES(30,1,'49a7c8f45541decf253d8142b679a442','create','stock__lots','6d36bc0b-fbc6-4e37-b520-57dfddda4541','',0,1,'["expires", "item", "place", "quantity"]','{"expires": "2027-06-22", "item": "5f9aa22c-d7bd-466b-9ef9-b224247163e4", "notes": null, "place": "612c57d4-49ac-4e45-a31e-749b0c600319", "quantity": 2.0}','[]',0,1,'2026-12-24T20:08:10+00:00');
INSERT INTO "core__sync_changes" VALUES(31,1,'e9f388aaccda52dcc64dc7bb2b6758f6','create','stock__items','b2bf24ea-d028-4012-943c-100dcecec8ca','',0,1,'["category", "expires", "minimum", "name", "quantity", "unit"]','{"category": "pantry", "drinking": null, "expires": "2027-11-09", "minimum": 4.0, "name": "Tinned soup", "notes": null, "place": null, "quantity": 4.0, "unit": "tins"}','[]',0,1,'2026-12-24T20:08:10+00:00');
INSERT INTO "core__sync_changes" VALUES(32,1,'e9f388aaccda52dcc64dc7bb2b6758f6','create','stock__lots','6cb4934e-2bfb-4f72-bbd7-f18e0ec561d5','',0,1,'["expires", "item", "place", "quantity"]','{"expires": "2027-11-09", "item": "b2bf24ea-d028-4012-943c-100dcecec8ca", "notes": null, "place": "612c57d4-49ac-4e45-a31e-749b0c600319", "quantity": 4.0}','[]',0,1,'2026-12-24T20:08:10+00:00');
INSERT INTO "core__sync_changes" VALUES(33,1,'49502a11f1e49bb90435136294974ea9','create','stock__items','72dc9056-c289-4934-82dd-815c04cdc17c','',0,1,'["category", "minimum", "name", "quantity", "unit"]','{"category": "pantry", "drinking": null, "expires": null, "minimum": 1.0, "name": "Oat milk", "notes": null, "place": null, "quantity": 0.0, "unit": "cartons"}','[]',0,1,'2026-12-24T20:08:10+00:00');
INSERT INTO "core__sync_changes" VALUES(34,1,'49502a11f1e49bb90435136294974ea9','create','stock__lots','f7b1f22e-383f-4124-b380-dcc9ab988c35','',0,1,'["expires", "item", "place", "quantity"]','{"expires": "2026-12-30", "item": "72dc9056-c289-4934-82dd-815c04cdc17c", "notes": null, "place": "612c57d4-49ac-4e45-a31e-749b0c600319", "quantity": 0.0}','[]',0,1,'2026-12-24T20:08:10+00:00');
INSERT INTO "core__sync_changes" VALUES(35,1,'d2517dfee8361f6c23a211bf5a16990a','create','stock__items','d69f5f5a-b4c5-4200-b744-8603247e62eb','',0,1,'["category", "expires", "minimum", "name", "quantity", "unit"]','{"category": "first_aid", "drinking": null, "expires": "2027-05-23", "minimum": 1.0, "name": "Paracetamol", "notes": null, "place": null, "quantity": 1.0, "unit": "packs"}','[]',0,1,'2026-12-24T20:08:10+00:00');
INSERT INTO "core__sync_changes" VALUES(36,1,'d2517dfee8361f6c23a211bf5a16990a','create','stock__lots','df988147-7032-43fb-b570-f11a705aca7f','',0,1,'["expires", "item", "place", "quantity"]','{"expires": "2027-05-23", "item": "d69f5f5a-b4c5-4200-b744-8603247e62eb", "notes": null, "place": "612c57d4-49ac-4e45-a31e-749b0c600319", "quantity": 1.0}','[]',0,1,'2026-12-24T20:08:10+00:00');
INSERT INTO "core__sync_changes" VALUES(37,1,'00f0986291a88d98020052855e012484','create','stock__items','fcf9e433-1cc0-4ff8-8b7f-7df63713f4ae','',0,1,'["category", "name", "quantity", "unit"]','{"category": "first_aid", "drinking": null, "expires": null, "minimum": null, "name": "Plasters", "notes": null, "place": null, "quantity": 20.0, "unit": "plasters"}','[]',0,1,'2026-12-24T20:08:10+00:00');
INSERT INTO "core__sync_changes" VALUES(38,1,'00f0986291a88d98020052855e012484','create','stock__lots','1d79623c-3a31-40df-aa29-37f1f8be6799','',0,1,'["item", "place", "quantity"]','{"expires": null, "item": "fcf9e433-1cc0-4ff8-8b7f-7df63713f4ae", "notes": null, "place": "612c57d4-49ac-4e45-a31e-749b0c600319", "quantity": 20.0}','[]',0,1,'2026-12-24T20:08:10+00:00');
INSERT INTO "core__sync_changes" VALUES(39,1,'c0e0297c3cc6d76e536d094b80ae9ecb','create','stock__items','3d7f64c1-786c-4063-bcdd-bac8091673b9','',0,1,'["category", "minimum", "name", "quantity", "unit"]','{"category": "power", "drinking": null, "expires": null, "minimum": 1.0, "name": "Torch", "notes": null, "place": null, "quantity": 1.0, "unit": "torches"}','[]',0,1,'2026-12-24T20:08:10+00:00');
INSERT INTO "core__sync_changes" VALUES(40,1,'c0e0297c3cc6d76e536d094b80ae9ecb','create','stock__lots','54e3e18a-377d-448d-930a-40aa41f5cf44','',0,1,'["item", "place", "quantity"]','{"expires": null, "item": "3d7f64c1-786c-4063-bcdd-bac8091673b9", "notes": null, "place": "3311589e-bf75-40da-8415-c195b403546f", "quantity": 1.0}','[]',0,1,'2026-12-24T20:08:10+00:00');
INSERT INTO "core__sync_changes" VALUES(41,1,'455ca94b3f05ee68f46df85ccda0aa9c','create','stock__items','dda71f28-17bb-4646-9983-edebc6bfbe5d','',0,1,'["category", "minimum", "name", "quantity", "unit"]','{"category": "power", "drinking": null, "expires": null, "minimum": 4.0, "name": "AA batteries", "notes": null, "place": null, "quantity": 2.0, "unit": "batteries"}','[]',0,1,'2026-12-24T20:08:10+00:00');
INSERT INTO "core__sync_changes" VALUES(42,1,'455ca94b3f05ee68f46df85ccda0aa9c','create','stock__lots','a15562a9-ebc1-40c1-ad35-ffd09f0ee2b9','',0,1,'["item", "place", "quantity"]','{"expires": null, "item": "dda71f28-17bb-4646-9983-edebc6bfbe5d", "notes": null, "place": "3311589e-bf75-40da-8415-c195b403546f", "quantity": 2.0}','[]',0,1,'2026-12-24T20:08:10+00:00');
INSERT INTO "core__sync_changes" VALUES(43,1,'64eda5d1cce62700745a93dd98cb1424','create','stock__items','88ed3ad1-29f5-4c0b-9afe-52a4af8a355f','',0,1,'["category", "minimum", "name", "quantity", "unit"]','{"category": "cleaning", "drinking": null, "expires": null, "minimum": 1.0, "name": "Washing-up liquid", "notes": null, "place": null, "quantity": 1.0, "unit": "bottles"}','[]',0,1,'2026-12-24T20:08:10+00:00');
INSERT INTO "core__sync_changes" VALUES(44,1,'64eda5d1cce62700745a93dd98cb1424','create','stock__lots','eedc9321-f69e-40ad-9f93-5ceba00f4256','',0,1,'["item", "place", "quantity"]','{"expires": null, "item": "88ed3ad1-29f5-4c0b-9afe-52a4af8a355f", "notes": null, "place": "211ebadc-02eb-474a-aed0-a431d2b4e4f7", "quantity": 1.0}','[]',0,1,'2026-12-24T20:08:10+00:00');
INSERT INTO "core__sync_changes" VALUES(45,1,'238e7b8257c516d1067c3fbc9cc6516e','create','stock__items','1abf6458-2d9d-4733-a0ae-8b6b39234c9e','',0,1,'["category", "minimum", "name", "quantity", "unit"]','{"category": "other", "drinking": null, "expires": null, "minimum": 1.0, "name": "Bike inner tube", "notes": null, "place": null, "quantity": 1.0, "unit": "tubes"}','[]',0,1,'2026-12-24T20:08:10+00:00');
INSERT INTO "core__sync_changes" VALUES(46,1,'238e7b8257c516d1067c3fbc9cc6516e','create','stock__lots','f623708d-9ed1-4106-adbb-de4f54431f53','',0,1,'["item", "place", "quantity"]','{"expires": null, "item": "1abf6458-2d9d-4733-a0ae-8b6b39234c9e", "notes": null, "place": "13a9f718-b446-47df-a635-66d9afcc3f83", "quantity": 1.0}','[]',0,1,'2026-12-24T20:08:10+00:00');
INSERT INTO "core__sync_changes" VALUES(47,1,'868f65c2b29a6bececafc325e9d4f67c','create','stock__items','e1247274-ae30-456b-85a8-0412817731b5','',0,1,'["category", "name", "quantity", "unit"]','{"category": "hardware", "drinking": null, "expires": null, "minimum": null, "name": "Picture hooks", "notes": null, "place": null, "quantity": 1.0, "unit": "packs"}','[]',0,1,'2026-12-24T20:08:10+00:00');
INSERT INTO "core__sync_changes" VALUES(48,1,'868f65c2b29a6bececafc325e9d4f67c','create','stock__lots','edef64f3-48c7-4cef-b70b-1f51f9b6480f','',0,1,'["item", "place", "quantity"]','{"expires": null, "item": "e1247274-ae30-456b-85a8-0412817731b5", "notes": null, "place": "3311589e-bf75-40da-8415-c195b403546f", "quantity": 1.0}','[]',0,1,'2026-12-24T20:08:10+00:00');
INSERT INTO "core__sync_changes" VALUES(49,1,'e7c98dedcc798c9bd9064cd3d00eabba','create','stock__movements','38b845d8-3ed9-4e4c-b549-70768d7cecd5','',0,1,'["amount", "currency", "happened_on", "item", "lot", "notes", "paid_total", "price_basis", "reason"]','{"amount": 12.0, "expires": null, "happened_on": "2026-12-16", "item": "c55adf5a-3783-407a-b0b2-66a7f56f977b", "lot": "1458ee0b-0ee6-4829-906e-db1358a8d0bb", "notes": "After the storm warning on the news.", "place": null, "reason": "bought"}','["currency", "paid_total", "price", "price_basis"]',0,1,'2026-12-24T20:08:10+00:00');
INSERT INTO "core__sync_changes" VALUES(50,1,'e7c98dedcc798c9bd9064cd3d00eabba','update','stock__lots','1458ee0b-0ee6-4829-906e-db1358a8d0bb','',1,2,'["quantity"]','{"quantity": 12.0}','[]',1,1,'2026-12-24T20:08:10+00:00');
INSERT INTO "core__sync_changes" VALUES(51,1,'e7c98dedcc798c9bd9064cd3d00eabba','update','stock__items','c55adf5a-3783-407a-b0b2-66a7f56f977b','',1,2,'["expires", "quantity"]','{"expires": "2027-08-21", "quantity": 12.0}','[]',1,1,'2026-12-24T20:08:10+00:00');
INSERT INTO "core__sync_changes" VALUES(52,1,'b9869b5fa012a679a474ec31d590e875','create','stock__movements','0355f6b5-4818-4ad6-b9e2-0fd64747d2fb','',0,1,'["amount", "currency", "happened_on", "item", "lot", "paid_total", "price_basis", "reason"]','{"amount": 1.0, "expires": null, "happened_on": "2026-12-21", "item": "b2bf24ea-d028-4012-943c-100dcecec8ca", "lot": "6cb4934e-2bfb-4f72-bbd7-f18e0ec561d5", "notes": null, "place": null, "reason": "used"}','["currency", "paid_total", "price", "price_basis"]',0,1,'2026-12-24T20:08:10+00:00');
INSERT INTO "core__sync_changes" VALUES(53,1,'b9869b5fa012a679a474ec31d590e875','update','stock__lots','6cb4934e-2bfb-4f72-bbd7-f18e0ec561d5','',1,2,'["quantity"]','{"quantity": 3.0}','[]',1,1,'2026-12-24T20:08:10+00:00');
INSERT INTO "core__sync_changes" VALUES(54,1,'b9869b5fa012a679a474ec31d590e875','update','stock__items','b2bf24ea-d028-4012-943c-100dcecec8ca','',1,2,'["quantity"]','{"quantity": 3.0}','[]',1,1,'2026-12-24T20:08:10+00:00');
INSERT INTO "core__sync_changes" VALUES(55,1,'796109f6755b8d337925b5188b4cc82d','create','stock__movements','f2d61ec3-9231-4f0b-a985-f6cd4e8ae352','',0,1,'["amount", "currency", "happened_on", "item", "lot", "paid_total", "price", "price_basis", "reason"]','{"amount": 2.0, "expires": null, "happened_on": "2026-12-23", "item": "72dc9056-c289-4934-82dd-815c04cdc17c", "lot": "f7b1f22e-383f-4124-b380-dcc9ab988c35", "notes": null, "place": null, "reason": "bought"}','["currency", "paid_total", "price", "price_basis"]',0,1,'2026-12-24T20:08:10+00:00');
INSERT INTO "core__sync_changes" VALUES(56,1,'796109f6755b8d337925b5188b4cc82d','update','stock__lots','f7b1f22e-383f-4124-b380-dcc9ab988c35','',1,2,'["quantity"]','{"quantity": 2.0}','[]',1,1,'2026-12-24T20:08:10+00:00');
INSERT INTO "core__sync_changes" VALUES(57,1,'796109f6755b8d337925b5188b4cc82d','update','stock__items','72dc9056-c289-4934-82dd-815c04cdc17c','',1,2,'["expires", "quantity"]','{"expires": "2026-12-30", "quantity": 2.0}','[]',1,1,'2026-12-24T20:08:10+00:00');
INSERT INTO "core__sync_changes" VALUES(58,1,'ab413661a3b5f6c29710cce13a6d3cf3','create','medical__kits','1d1b0000-8b69-4ec2-ade4-448885e8a03c','',0,1,'["kept", "last_checked", "name", "place"]','{"kept": "home", "last_checked": "2026-12-04", "name": "Small first aid kit", "next_check": null, "notes": null, "place": "612c57d4-49ac-4e45-a31e-749b0c600319"}','[]',0,1,'2026-12-24T20:08:10+00:00');
INSERT INTO "core__sync_changes" VALUES(59,1,'06fbd8b910df96457fd0a3eade0fd8f4','create','medical__kit_checks','9dff218d-b6d4-47b0-800e-1ed7253c1e73','',0,1,'["checked_by", "checked_on", "kit", "notes"]','{"checked_by": "ef62a53b-8a9a-4e7e-b17e-b25fdc75df46", "checked_on": "2026-12-04", "kit": "1d1b0000-8b69-4ec2-ade4-448885e8a03c", "next_check": null, "notes": "Checked supplies; next check date not chosen yet."}','[]',0,1,'2026-12-24T20:08:10+00:00');
INSERT INTO "core__sync_changes" VALUES(60,1,'ee6240da5e47603215e341a91a7bdbe7','create','home_layout__exits','a0cfa3a0-893f-4a41-808b-43f18c9bbdab','',0,1,'["floor", "name", "place", "route"]','{"access_hint": null, "floor": "Second floor", "name": "Flat door", "notes": null, "place": "ec946136-ba38-4610-b1f6-ebe6ba928591", "route": "Out of the flat door and down the shared stairs to the street door."}','[]',0,1,'2026-12-24T20:08:10+00:00');
INSERT INTO "core__sync_changes" VALUES(61,1,'ca75c40227329380857b9308d40bfca7','create','home_layout__meters','4321ce0b-f096-41c8-a9f7-bfe5f198f9d7','',0,1,'["how_to_find", "kind", "name", "place"]','{"access_hint": null, "how_to_find": "Inside the kitchen cupboard.", "kind": "water", "name": "Flat water meter", "place": "612c57d4-49ac-4e45-a31e-749b0c600319"}','[]',0,1,'2026-12-24T20:08:10+00:00');
INSERT INTO "core__sync_changes" VALUES(62,1,'778d93eaa125b3dfd405f61ed3ca7e6b','create','vehicles__vehicles','7193700c-54a8-4d01-b6c9-d40b3e881ec0','',0,1,'["name", "notes", "registration_due"]','{"emergency_kit": null, "name": "Small car", "notes": "Parked on the street outside the flats.", "parked_at": null, "registration_due": "2027-04-13", "roadside_contact": null}','["registration"]',0,1,'2026-12-24T20:08:10+00:00');
INSERT INTO "core__sync_changes" VALUES(63,1,'01b96c41c8aca9eacd1cada7973f3976','create','vehicles__services','b54cfb8b-f534-4a52-a67d-2f05afd83c9c','',0,1,'["last_done", "name", "next_due", "vehicle"]','{"last_done": "2026-01-13", "name": "MOT test", "next_due": "2027-01-13", "notes": null, "vehicle": "7193700c-54a8-4d01-b6c9-d40b3e881ec0"}','[]',0,1,'2026-12-24T20:08:10+00:00');
INSERT INTO "core__sync_changes" VALUES(64,1,'ba01147da43c9a52e21d43b95b9699e1','create','vehicle_running__readings','e6132f30-d4ab-4adc-8b2f-dd5e31d9a473','',0,1,'["distance", "read_at", "unit", "vehicle"]','{"distance": 70200, "notes": null, "read_at": "2026-12-23T17:00:00", "unit": "mi", "vehicle": "7193700c-54a8-4d01-b6c9-d40b3e881ec0"}','[]',0,1,'2026-12-24T20:08:10+00:00');
INSERT INTO "core__sync_changes" VALUES(65,1,'c3c81e7d893028ce8871f04951d4034c','create','vehicle_running__estimates','93995f2e-4ad1-4219-9152-51dfcfae4f3b','',0,1,'["amount", "kind", "quoted_on", "service"]','{"amount": 5500, "good_until": null, "kind": "other", "provider": null, "quoted_on": "2026-12-20", "scope": null, "service": "b54cfb8b-f534-4a52-a67d-2f05afd83c9c"}','["notes"]',0,1,'2026-12-24T20:08:10+00:00');
INSERT INTO "core__sync_changes" VALUES(66,1,'49ff1bfa9b7b59a19fdb73e9e75a9797','create','documents__documents','87754938-7d0d-4c28-9e23-343974a1386e','',0,1,'["holder", "kind", "name", "place"]','{"holder": "ef62a53b-8a9a-4e7e-b17e-b25fdc75df46", "kind": "property", "name": "Tenancy agreement", "notes": null, "place": "3311589e-bf75-40da-8415-c195b403546f", "renew_by": null}','[]',0,1,'2026-12-24T20:08:10+00:00');
INSERT INTO "core__sync_changes" VALUES(67,1,'18acfe8e97a47f9da57b311c85c88910','create','documents__documents','5f700ca4-ad20-49c7-b2d8-bf4b15aa6a76','',0,1,'["holder", "kind", "name", "renew_by"]','{"holder": "ef62a53b-8a9a-4e7e-b17e-b25fdc75df46", "kind": "warranty", "name": "Bicycle warranty", "notes": null, "place": null, "renew_by": "2027-04-23"}','[]',0,1,'2026-12-24T20:08:10+00:00');
INSERT INTO "core__sync_changes" VALUES(68,1,'9c59c4531cf7f5a372d83ea3a8102b67','create','home_care__jobs','0eaef9dc-0b5f-47ff-b4ea-ef18ce4e4d11','',0,1,'["kind", "name", "next_due", "notes", "place", "who_does_it"]','{"kind": "heating_cooling", "last_done": null, "name": "Boiler service", "next_due": "2027-02-02", "notes": "The letting agent books the engineer and sends the date.", "place": "3311589e-bf75-40da-8415-c195b403546f", "repeat_count": null, "repeat_unit": null, "who_does_it": "dcaadea7-894a-4833-8930-51f9a8da308e"}','[]',0,1,'2026-12-24T20:08:10+00:00');
INSERT INTO "core__sync_changes" VALUES(69,1,'ebfe8cdae632c5a1d5aa29c9d8d334cf','create','home_care__jobs','62db1359-a132-406d-bef8-6bad6b4dc49e','',0,1,'["kind", "name", "who_does_it"]','{"kind": "heating_cooling", "last_done": null, "name": "Bleed the radiators", "next_due": null, "notes": null, "place": null, "repeat_count": null, "repeat_unit": null, "who_does_it": "ef62a53b-8a9a-4e7e-b17e-b25fdc75df46"}','[]',0,1,'2026-12-24T20:08:10+00:00');
INSERT INTO "core__sync_changes" VALUES(70,1,'c3c3ce43e4f0f808519305192d5c916b','create','lent_out__loans','387561c3-41d3-48f8-bd67-2e2b68e339b5','',0,1,'["borrower", "due_back", "lent_on", "name", "status"]','{"borrower": "3e17cee6-e7c7-4919-8ef9-e5f00f17641b", "due_back": "2026-12-22", "lent_on": "2026-12-04", "name": "Spare bike pump", "notes": null, "returned_on": null, "status": "out", "stock_item": null}','[]',0,1,'2026-12-24T20:08:10+00:00');
INSERT INTO "core__sync_changes" VALUES(71,1,'e7cc2f54fcaabcaee44313f10aaa5922','create','garden__beds','86c934f9-eb30-4b1a-90b2-a4e808052136','',0,1,'["name", "place"]','{"name": "Kitchen windowsill pot", "notes": null, "place": "b634951f-91a2-45be-b495-4376d546dee5"}','[]',0,1,'2026-12-24T20:08:10+00:00');
INSERT INTO "core__sync_changes" VALUES(72,1,'6f10ddd6d2cd26d84ec33eb190151573','create','garden__crops','3c864c97-0984-4f07-8c61-a1ec9cd8ccfb','',0,1,'["name", "variety"]','{"name": "Parsley", "notes": null, "variety": "Example leaf"}','[]',0,1,'2026-12-24T20:08:10+00:00');
INSERT INTO "core__sync_changes" VALUES(73,1,'8133f133a3bc2b63b39bbe223a8cf186','create','garden__plantings','3e3e31b5-416b-41f1-a0f2-f9376d975d89','',0,1,'["bed", "crop", "name", "planted_on", "quantity"]','{"bed": "86c934f9-eb30-4b1a-90b2-a4e808052136", "crop": "3c864c97-0984-4f07-8c61-a1ec9cd8ccfb", "name": "Windowsill parsley 2026", "notes": null, "planted_on": "2026-11-19", "quantity": 1}','[]',0,1,'2026-12-24T20:08:10+00:00');
INSERT INTO "core__sync_changes" VALUES(74,1,'f2e206747f244319e7dc15b0d1aea03d','create','garden__harvests','27f0ed3b-a84b-4503-b8a1-98738c075625','',0,1,'["amount", "harvested_on", "planting", "unit"]','{"amount": 1.0, "harvested_on": "2026-12-22", "notes": null, "planting": "3e3e31b5-416b-41f1-a0f2-f9376d975d89", "unit": "bunches"}','[]',0,1,'2026-12-24T20:08:10+00:00');
INSERT INTO "core__sync_changes" VALUES(75,1,'058938386bbdac5d712389c0c2f4d675','create','garden__jobs','8bb5eeec-4765-4347-bcd0-4cd2619106e0','',0,1,'["bed", "done", "due_on", "title"]','{"bed": "86c934f9-eb30-4b1a-90b2-a4e808052136", "done": 0, "done_on": null, "due_on": "2026-12-30", "notes": null, "title": "Check windowsill pot"}','[]',0,1,'2026-12-24T20:08:10+00:00');
INSERT INTO "core__sync_changes" VALUES(76,1,'9fc62149b2a430b200c9d5c1bfab5370','create','wine__wines','a78b3f8b-bda7-462d-a54c-ce38ace54c02','',0,1,'["grape", "name", "producer", "region", "vintage"]','{"grape": "Ros\u00e9 blend", "name": "Weekend Ros\u00e9", "producer": "Example Vineyard", "region": "Fictional Valley", "vintage": 2024}','[]',0,1,'2026-12-24T20:08:10+00:00');
INSERT INTO "core__sync_changes" VALUES(77,1,'f7b5f3485e6cbeabfbe1590e17779bcf','create','wine__bottles','4ff39a83-b4ad-4a9b-9637-f96a913c00e5','',0,1,'["bought_on", "place", "quantity", "wine"]','{"bought_on": "2026-12-16", "place": "Kitchen cupboard", "price": null, "quantity": 1, "wine": "a78b3f8b-bda7-462d-a54c-ce38ace54c02"}','[]',0,1,'2026-12-24T20:08:10+00:00');
INSERT INTO "core__sync_changes" VALUES(78,1,'fd222b5ab2d3e23350aed9ea72f1fab1','create','wine__tastings','63358de7-4ce2-45c5-bb83-ff83be942efb','',0,1,'["notes", "tasted_on", "wine"]','{"notes": "Light and easy to remember.", "tasted_on": "2026-12-21", "wine": "a78b3f8b-bda7-462d-a54c-ce38ace54c02"}','[]',0,1,'2026-12-24T20:08:10+00:00');
INSERT INTO "core__sync_changes" VALUES(79,1,'963c34fb59a6e9f48c8560751359eac2','create','utilities__services','3f8e9892-4964-4e54-84e3-4c6bd77e45df','',0,1,'["account_last4", "fault_contact", "kind", "meter", "name", "provider"]','{"fault_contact": "001f458c-2f6d-4629-8fe8-1b21ee540e89", "kind": "water", "meter": "4321ce0b-f096-41c8-a9f7-bfe5f198f9d7", "name": "Flat water", "provider": "e0220f1e-6a04-40b3-ae0c-edb825e30e3a"}','["account_last4", "notes"]',0,1,'2026-12-24T20:08:10+00:00');
INSERT INTO "core__sync_changes" VALUES(80,1,'c86270e2dbe1d3ab13da3c8389465ace','create','bills_insurance__commitments','417e19ad-86bd-47b7-9d7a-ff6d36c1bd07','',0,1,'["amount", "category", "covers", "frequency", "kind", "name", "next_due", "reference_last4", "vehicle"]','{"category": "vehicle", "frequency": "yearly", "kind": "policy", "name": "Family car insurance", "next_due": "2027-01-11", "place": null, "provider": null, "vehicle": "7193700c-54a8-4d01-b6c9-d40b3e881ec0"}','["amount", "covers", "notes", "reference_last4"]',0,1,'2026-12-24T20:08:10+00:00');
INSERT INTO "core__sync_changes" VALUES(81,1,'77e91b88e9b41543dd0757fa027f2b5a','create','readiness__answers','63c4219a-72a2-4bca-a353-0ab362052fe1','',0,1,'["answer", "answered_on", "note", "prompt", "review_on"]','{"answer": "not_yet", "answered_on": "2026-12-24", "note": "Choose a local warning source.", "prompt": "storm-storm-alerts", "record": null, "record_check": null, "review_on": "2027-01-23"}','[]',0,1,'2026-12-24T20:08:10+00:00');
INSERT INTO "core__sync_changes" VALUES(82,1,'47a936712f4ee5adf0692bec149da83c','create','readiness__answers','859480ec-7792-411d-8e91-60e900c16180','',0,1,'["answer", "answered_on", "note", "prompt", "review_on"]','{"answer": "not_yet", "answered_on": "2026-12-20", "note": "Chris is the contact, but his phone number still needs adding.", "prompt": "leaving-contact-away", "record": null, "record_check": null, "review_on": "2027-01-19"}','[]',0,1,'2026-12-24T20:08:10+00:00');
INSERT INTO "core__sync_changes" VALUES(83,1,'03a95a539d698e2a769dac17e302bd8d','create','readiness__drill_runs','7ffe8442-b490-4322-9cc4-419e05dc9e1b','',0,1,'["practised_on", "review_on", "scenario", "scenario_version", "started_on", "status"]','{"practised_on": "2026-12-23", "review_on": "2027-12-23", "scenario": "bedroom-fire-night", "scenario_version": 1, "started_on": "2026-12-23", "status": "practised"}','[]',0,1,'2026-12-24T20:08:10+00:00');
INSERT INTO "core__sync_changes" VALUES(84,1,'fa1399a516d6a0172f5f2a6e9ac0d996','create','routines__routines','e4b96fff-af14-4c24-a3ca-8f120a96bdd2','',0,1,'["first_due", "name", "next_due", "paused", "place", "repeat_count", "repeat_unit"]','{"first_due": "2026-12-25", "last_done": null, "name": "Water the windowsill herbs", "next_due": "2026-12-25", "notes": null, "paused": 0, "place": "b634951f-91a2-45be-b495-4376d546dee5", "repeat_count": 3, "repeat_unit": "days", "who": null}','[]',0,1,'2026-12-24T20:08:10+00:00');
INSERT INTO "core__sync_changes" VALUES(85,1,'60f0917371beaee88e7d8682215a22d5','create','routines__routines','0ce6cf9b-4365-4292-88b4-6a9ea774b33c','',0,1,'["name", "paused", "place"]','{"first_due": null, "last_done": null, "name": "Defrost the freezer", "next_due": null, "notes": null, "paused": 0, "place": "9c6a1a79-38c9-4489-a170-1b2af99af5c7", "repeat_count": null, "repeat_unit": null, "who": null}','[]',0,1,'2026-12-24T20:08:10+00:00');
CREATE TABLE core__sync_epochs (
    epoch INTEGER PRIMARY KEY,
    started_at TEXT NOT NULL,
    reason TEXT NOT NULL,
    new_ids INTEGER NOT NULL DEFAULT 0
);
INSERT INTO "core__sync_epochs" VALUES(1,'2026-12-24T20:08:10+00:00','Permanent record IDs started on this computer.',0);
CREATE TABLE core__sync_held (
    table_name TEXT NOT NULL,
    global_id TEXT NOT NULL,
    column_name TEXT NOT NULL,
    since TEXT NOT NULL,
    PRIMARY KEY (table_name, global_id, column_name)
);
CREATE TABLE core__sync_state (
    key TEXT PRIMARY KEY,
    value TEXT NOT NULL,
    updated_at TEXT NOT NULL
);
INSERT INTO "core__sync_state" VALUES('household_id','94187761-f4a5-492e-8f39-d6b7983e35ef','2026-12-24T20:08:10+00:00');
INSERT INTO "core__sync_state" VALUES('exchange_schema','1','2026-12-24T20:08:10+00:00');
INSERT INTO "core__sync_state" VALUES('epoch','1','2026-12-24T20:08:10+00:00');
CREATE TABLE core__sync_tables (
    table_name TEXT PRIMARY KEY,
    since TEXT NOT NULL
);
INSERT INTO "core__sync_tables" VALUES('people__people','2026-12-24T20:08:09+00:00');
INSERT INTO "core__sync_tables" VALUES('people__roles','2026-12-24T20:08:09+00:00');
INSERT INTO "core__sync_tables" VALUES('people__important_info','2026-12-24T20:08:09+00:00');
INSERT INTO "core__sync_tables" VALUES('stock__places','2026-12-24T20:08:09+00:00');
INSERT INTO "core__sync_tables" VALUES('stock__items','2026-12-24T20:08:09+00:00');
INSERT INTO "core__sync_tables" VALUES('stock__lots','2026-12-24T20:08:09+00:00');
INSERT INTO "core__sync_tables" VALUES('stock__movements','2026-12-24T20:08:09+00:00');
INSERT INTO "core__sync_tables" VALUES('stock__refunds','2026-12-24T20:08:09+00:00');
INSERT INTO "core__sync_tables" VALUES('stock__connections','2026-12-24T20:08:09+00:00');
INSERT INTO "core__sync_tables" VALUES('vehicles__vehicles','2026-12-24T20:08:09+00:00');
INSERT INTO "core__sync_tables" VALUES('vehicles__insurance','2026-12-24T20:08:09+00:00');
INSERT INTO "core__sync_tables" VALUES('vehicles__services','2026-12-24T20:08:09+00:00');
INSERT INTO "core__sync_tables" VALUES('bills_insurance__commitments','2026-12-24T20:08:09+00:00');
INSERT INTO "core__sync_tables" VALUES('documents__documents','2026-12-24T20:08:09+00:00');
INSERT INTO "core__sync_tables" VALUES('documents__copy_places','2026-12-24T20:08:09+00:00');
INSERT INTO "core__sync_tables" VALUES('garden__beds','2026-12-24T20:08:09+00:00');
INSERT INTO "core__sync_tables" VALUES('garden__crops','2026-12-24T20:08:09+00:00');
INSERT INTO "core__sync_tables" VALUES('garden__plantings','2026-12-24T20:08:09+00:00');
INSERT INTO "core__sync_tables" VALUES('garden__harvests','2026-12-24T20:08:09+00:00');
INSERT INTO "core__sync_tables" VALUES('garden__jobs','2026-12-24T20:08:09+00:00');
INSERT INTO "core__sync_tables" VALUES('home_care__jobs','2026-12-24T20:08:09+00:00');
INSERT INTO "core__sync_tables" VALUES('home_care__work_done','2026-12-24T20:08:09+00:00');
INSERT INTO "core__sync_tables" VALUES('home_layout__exits','2026-12-24T20:08:09+00:00');
INSERT INTO "core__sync_tables" VALUES('home_layout__shutoffs','2026-12-24T20:08:09+00:00');
INSERT INTO "core__sync_tables" VALUES('home_layout__equipment','2026-12-24T20:08:09+00:00');
INSERT INTO "core__sync_tables" VALUES('home_layout__meters','2026-12-24T20:08:09+00:00');
INSERT INTO "core__sync_tables" VALUES('lent_out__loans','2026-12-24T20:08:09+00:00');
INSERT INTO "core__sync_tables" VALUES('medical__kits','2026-12-24T20:08:09+00:00');
INSERT INTO "core__sync_tables" VALUES('medical__kit_checks','2026-12-24T20:08:09+00:00');
INSERT INTO "core__sync_tables" VALUES('medical__training','2026-12-24T20:08:09+00:00');
INSERT INTO "core__sync_tables" VALUES('medicine_doses__doses','2026-12-24T20:08:09+00:00');
INSERT INTO "core__sync_tables" VALUES('money__accounts','2026-12-24T20:08:10+00:00');
INSERT INTO "core__sync_tables" VALUES('money__transactions','2026-12-24T20:08:10+00:00');
INSERT INTO "core__sync_tables" VALUES('money__transfers','2026-12-24T20:08:10+00:00');
INSERT INTO "core__sync_tables" VALUES('money__categories','2026-12-24T20:08:10+00:00');
INSERT INTO "core__sync_tables" VALUES('money__tags','2026-12-24T20:08:10+00:00');
INSERT INTO "core__sync_tables" VALUES('money__bank_layouts','2026-12-24T20:08:10+00:00');
INSERT INTO "core__sync_tables" VALUES('pets__pets','2026-12-24T20:08:10+00:00');
INSERT INTO "core__sync_tables" VALUES('pets__treatments','2026-12-24T20:08:10+00:00');
INSERT INTO "core__sync_tables" VALUES('pets__given','2026-12-24T20:08:10+00:00');
INSERT INTO "core__sync_tables" VALUES('pets__weigh_ins','2026-12-24T20:08:10+00:00');
INSERT INTO "core__sync_tables" VALUES('pets__vet_visits','2026-12-24T20:08:10+00:00');
INSERT INTO "core__sync_tables" VALUES('pet_feeding__servings','2026-12-24T20:08:10+00:00');
INSERT INTO "core__sync_tables" VALUES('pet_feeding__complete_weeks','2026-12-24T20:08:10+00:00');
INSERT INTO "core__sync_tables" VALUES('readiness__answers','2026-12-24T20:08:10+00:00');
INSERT INTO "core__sync_tables" VALUES('readiness__drill_runs','2026-12-24T20:08:10+00:00');
INSERT INTO "core__sync_tables" VALUES('readiness__drill_steps','2026-12-24T20:08:10+00:00');
INSERT INTO "core__sync_tables" VALUES('routines__routines','2026-12-24T20:08:10+00:00');
INSERT INTO "core__sync_tables" VALUES('routines__times','2026-12-24T20:08:10+00:00');
INSERT INTO "core__sync_tables" VALUES('utilities__services','2026-12-24T20:08:10+00:00');
INSERT INTO "core__sync_tables" VALUES('vehicle_running__readings','2026-12-24T20:08:10+00:00');
INSERT INTO "core__sync_tables" VALUES('vehicle_running__estimates','2026-12-24T20:08:10+00:00');
INSERT INTO "core__sync_tables" VALUES('wine__wines','2026-12-24T20:08:10+00:00');
INSERT INTO "core__sync_tables" VALUES('wine__bottles','2026-12-24T20:08:10+00:00');
INSERT INTO "core__sync_tables" VALUES('wine__tastings','2026-12-24T20:08:10+00:00');
CREATE TABLE core__views (
    id INTEGER PRIMARY KEY,
    view_key TEXT NOT NULL UNIQUE,
    version INTEGER NOT NULL DEFAULT 1,
    name TEXT NOT NULL CHECK (length(name) BETWEEN 1 AND 60),
    on_home INTEGER NOT NULL DEFAULT 0 CHECK (on_home IN (0, 1)),
    panels TEXT NOT NULL DEFAULT '[]' CHECK (json_valid(panels) AND json_type(panels) = 'array'),
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    deleted_at TEXT
);
CREATE TABLE documents__copy_places (
    id INTEGER PRIMARY KEY,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    review_status TEXT NOT NULL DEFAULT 'confirmed',
    source TEXT NOT NULL DEFAULT 'person',
    batch_id INTEGER,
    edited_by_person INTEGER NOT NULL DEFAULT 0,
    deleted_at TEXT,
    name TEXT
, global_id TEXT, row_revision INTEGER NOT NULL DEFAULT 0);
CREATE TABLE documents__documents (
    id INTEGER PRIMARY KEY,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    review_status TEXT NOT NULL DEFAULT 'confirmed',
    source TEXT NOT NULL DEFAULT 'person',
    batch_id INTEGER,
    edited_by_person INTEGER NOT NULL DEFAULT 0,
    deleted_at TEXT,
    name TEXT,
    kind TEXT,
    holder INTEGER REFERENCES people__people(id) ON DELETE SET NULL,
    place INTEGER REFERENCES stock__places(id) ON DELETE RESTRICT,
    renew_by TEXT,
    notes TEXT
, global_id TEXT, row_revision INTEGER NOT NULL DEFAULT 0);
INSERT INTO "documents__documents" VALUES(1,'2026-12-24T20:08:10+00:00','2026-12-24T20:08:10+00:00','confirmed','person',NULL,0,NULL,'Tenancy agreement','property',1,6,NULL,NULL,'87754938-7d0d-4c28-9e23-343974a1386e',1);
INSERT INTO "documents__documents" VALUES(2,'2026-12-24T20:08:10+00:00','2026-12-24T20:08:10+00:00','confirmed','person',NULL,0,NULL,'Bicycle warranty','warranty',1,NULL,'2027-04-23',NULL,'5f700ca4-ad20-49c7-b2d8-bf4b15aa6a76',1);
CREATE TABLE documents__documents__copies (
    from_id INTEGER NOT NULL REFERENCES documents__documents(id) ON DELETE CASCADE,
    to_id INTEGER NOT NULL REFERENCES documents__copy_places(id) ON DELETE CASCADE,
    PRIMARY KEY (from_id, to_id)
);
CREATE TABLE garden__beds (
    id INTEGER PRIMARY KEY,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    review_status TEXT NOT NULL DEFAULT 'confirmed',
    source TEXT NOT NULL DEFAULT 'person',
    batch_id INTEGER,
    edited_by_person INTEGER NOT NULL DEFAULT 0,
    deleted_at TEXT,
    name TEXT,
    place INTEGER REFERENCES stock__places(id) ON DELETE RESTRICT,
    notes TEXT
, global_id TEXT, row_revision INTEGER NOT NULL DEFAULT 0);
INSERT INTO "garden__beds" VALUES(1,'2026-12-24T20:08:10+00:00','2026-12-24T20:08:10+00:00','confirmed','person',NULL,0,NULL,'Kitchen windowsill pot',8,NULL,'86c934f9-eb30-4b1a-90b2-a4e808052136',1);
CREATE TABLE garden__crops (
    id INTEGER PRIMARY KEY,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    review_status TEXT NOT NULL DEFAULT 'confirmed',
    source TEXT NOT NULL DEFAULT 'person',
    batch_id INTEGER,
    edited_by_person INTEGER NOT NULL DEFAULT 0,
    deleted_at TEXT,
    name TEXT,
    variety TEXT,
    notes TEXT
, global_id TEXT, row_revision INTEGER NOT NULL DEFAULT 0);
INSERT INTO "garden__crops" VALUES(1,'2026-12-24T20:08:10+00:00','2026-12-24T20:08:10+00:00','confirmed','person',NULL,0,NULL,'Parsley','Example leaf',NULL,'3c864c97-0984-4f07-8c61-a1ec9cd8ccfb',1);
CREATE TABLE garden__harvests (
    id INTEGER PRIMARY KEY,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    review_status TEXT NOT NULL DEFAULT 'confirmed',
    source TEXT NOT NULL DEFAULT 'person',
    batch_id INTEGER,
    edited_by_person INTEGER NOT NULL DEFAULT 0,
    deleted_at TEXT,
    planting INTEGER REFERENCES garden__plantings(id) ON DELETE RESTRICT,
    harvested_on TEXT,
    amount REAL,
    unit TEXT,
    notes TEXT
, global_id TEXT, row_revision INTEGER NOT NULL DEFAULT 0);
INSERT INTO "garden__harvests" VALUES(1,'2026-12-24T20:08:10+00:00','2026-12-24T20:08:10+00:00','confirmed','person',NULL,0,NULL,1,'2026-12-22',1.0,'bunches',NULL,'27f0ed3b-a84b-4503-b8a1-98738c075625',1);
CREATE TABLE garden__jobs (
    id INTEGER PRIMARY KEY,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    review_status TEXT NOT NULL DEFAULT 'confirmed',
    source TEXT NOT NULL DEFAULT 'person',
    batch_id INTEGER,
    edited_by_person INTEGER NOT NULL DEFAULT 0,
    deleted_at TEXT,
    title TEXT,
    bed INTEGER REFERENCES garden__beds(id) ON DELETE RESTRICT,
    due_on TEXT,
    done INTEGER,
    notes TEXT
, done_on TEXT, global_id TEXT, row_revision INTEGER NOT NULL DEFAULT 0);
INSERT INTO "garden__jobs" VALUES(1,'2026-12-24T20:08:10+00:00','2026-12-24T20:08:10+00:00','confirmed','person',NULL,0,NULL,'Check windowsill pot',1,'2026-12-30',0,NULL,NULL,'8bb5eeec-4765-4347-bcd0-4cd2619106e0',1);
CREATE TABLE garden__plantings (
    id INTEGER PRIMARY KEY,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    review_status TEXT NOT NULL DEFAULT 'confirmed',
    source TEXT NOT NULL DEFAULT 'person',
    batch_id INTEGER,
    edited_by_person INTEGER NOT NULL DEFAULT 0,
    deleted_at TEXT,
    name TEXT,
    bed INTEGER REFERENCES garden__beds(id) ON DELETE RESTRICT,
    crop INTEGER REFERENCES garden__crops(id) ON DELETE RESTRICT,
    planted_on TEXT,
    quantity INTEGER,
    notes TEXT
, global_id TEXT, row_revision INTEGER NOT NULL DEFAULT 0);
INSERT INTO "garden__plantings" VALUES(1,'2026-12-24T20:08:10+00:00','2026-12-24T20:08:10+00:00','confirmed','person',NULL,0,NULL,'Windowsill parsley 2026',1,1,'2026-11-19',1,NULL,'3e3e31b5-416b-41f1-a0f2-f9376d975d89',1);
CREATE TABLE home_care__jobs (
    id INTEGER PRIMARY KEY,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    review_status TEXT NOT NULL DEFAULT 'confirmed',
    source TEXT NOT NULL DEFAULT 'person',
    batch_id INTEGER,
    edited_by_person INTEGER NOT NULL DEFAULT 0,
    deleted_at TEXT,
    name TEXT,
    kind TEXT,
    place INTEGER REFERENCES stock__places(id) ON DELETE RESTRICT,
    who_does_it INTEGER REFERENCES people__people(id) ON DELETE SET NULL,
    last_done TEXT,
    next_due TEXT,
    notes TEXT
, repeat_count INTEGER, repeat_unit TEXT, global_id TEXT, row_revision INTEGER NOT NULL DEFAULT 0);
INSERT INTO "home_care__jobs" VALUES(1,'2026-12-24T20:08:10+00:00','2026-12-24T20:08:10+00:00','confirmed','person',NULL,0,NULL,'Boiler service','heating_cooling',6,5,NULL,'2027-02-02','The letting agent books the engineer and sends the date.',NULL,NULL,'0eaef9dc-0b5f-47ff-b4ea-ef18ce4e4d11',1);
INSERT INTO "home_care__jobs" VALUES(2,'2026-12-24T20:08:10+00:00','2026-12-24T20:08:10+00:00','confirmed','person',NULL,0,NULL,'Bleed the radiators','heating_cooling',NULL,1,NULL,NULL,NULL,NULL,NULL,'62db1359-a132-406d-bef8-6bad6b4dc49e',1);
CREATE TABLE home_care__work_done (
    id INTEGER PRIMARY KEY,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    review_status TEXT NOT NULL DEFAULT 'confirmed',
    source TEXT NOT NULL DEFAULT 'person',
    batch_id INTEGER,
    edited_by_person INTEGER NOT NULL DEFAULT 0,
    deleted_at TEXT,
    job INTEGER REFERENCES home_care__jobs(id) ON DELETE CASCADE,
    done_on TEXT,
    done_by INTEGER REFERENCES people__people(id) ON DELETE SET NULL,
    notes TEXT
, global_id TEXT, row_revision INTEGER NOT NULL DEFAULT 0);
CREATE TABLE home_layout__equipment (
    id INTEGER PRIMARY KEY,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    review_status TEXT NOT NULL DEFAULT 'confirmed',
    source TEXT NOT NULL DEFAULT 'person',
    batch_id INTEGER,
    edited_by_person INTEGER NOT NULL DEFAULT 0,
    deleted_at TEXT,
    name TEXT,
    kind TEXT,
    place INTEGER REFERENCES stock__places(id) ON DELETE RESTRICT,
    last_tested TEXT,
    battery_changed TEXT,
    next_check TEXT,
    notes TEXT
, access_details TEXT, access_hint TEXT, global_id TEXT, row_revision INTEGER NOT NULL DEFAULT 0);
CREATE TABLE home_layout__exits (
    id INTEGER PRIMARY KEY,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    review_status TEXT NOT NULL DEFAULT 'confirmed',
    source TEXT NOT NULL DEFAULT 'person',
    batch_id INTEGER,
    edited_by_person INTEGER NOT NULL DEFAULT 0,
    deleted_at TEXT,
    name TEXT,
    floor TEXT,
    place INTEGER REFERENCES stock__places(id) ON DELETE RESTRICT,
    route TEXT,
    notes TEXT
, access_details TEXT, access_hint TEXT, global_id TEXT, row_revision INTEGER NOT NULL DEFAULT 0);
INSERT INTO "home_layout__exits" VALUES(1,'2026-12-24T20:08:10+00:00','2026-12-24T20:08:10+00:00','confirmed','person',NULL,0,NULL,'Flat door','Second floor',2,'Out of the flat door and down the shared stairs to the street door.',NULL,NULL,NULL,'a0cfa3a0-893f-4a41-808b-43f18c9bbdab',1);
CREATE TABLE home_layout__meters (
    id INTEGER PRIMARY KEY,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    review_status TEXT NOT NULL DEFAULT 'confirmed',
    source TEXT NOT NULL DEFAULT 'person',
    batch_id INTEGER,
    edited_by_person INTEGER NOT NULL DEFAULT 0,
    deleted_at TEXT,
    name TEXT,
    kind TEXT,
    place INTEGER REFERENCES stock__places(id) ON DELETE RESTRICT,
    how_to_find TEXT
, access_details TEXT, access_hint TEXT, global_id TEXT, row_revision INTEGER NOT NULL DEFAULT 0);
INSERT INTO "home_layout__meters" VALUES(1,'2026-12-24T20:08:10+00:00','2026-12-24T20:08:10+00:00','confirmed','person',NULL,0,NULL,'Flat water meter','water',4,'Inside the kitchen cupboard.',NULL,NULL,'4321ce0b-f096-41c8-a9f7-bfe5f198f9d7',1);
CREATE TABLE home_layout__shutoffs (
    id INTEGER PRIMARY KEY,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    review_status TEXT NOT NULL DEFAULT 'confirmed',
    source TEXT NOT NULL DEFAULT 'person',
    batch_id INTEGER,
    edited_by_person INTEGER NOT NULL DEFAULT 0,
    deleted_at TEXT,
    name TEXT,
    kind TEXT,
    place INTEGER REFERENCES stock__places(id) ON DELETE RESTRICT,
    how_to_find TEXT,
    notes TEXT
, access_details TEXT, access_hint TEXT, global_id TEXT, row_revision INTEGER NOT NULL DEFAULT 0);
CREATE TABLE lent_out__loans (
    id INTEGER PRIMARY KEY,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    review_status TEXT NOT NULL DEFAULT 'confirmed',
    source TEXT NOT NULL DEFAULT 'person',
    batch_id INTEGER,
    edited_by_person INTEGER NOT NULL DEFAULT 0,
    deleted_at TEXT,
    name TEXT,
    stock_item INTEGER REFERENCES stock__items(id) ON DELETE SET NULL,
    borrower INTEGER REFERENCES people__people(id) ON DELETE RESTRICT,
    lent_on TEXT,
    due_back TEXT,
    status TEXT,
    returned_on TEXT,
    notes TEXT
, global_id TEXT, row_revision INTEGER NOT NULL DEFAULT 0);
INSERT INTO "lent_out__loans" VALUES(1,'2026-12-24T20:08:10+00:00','2026-12-24T20:08:10+00:00','confirmed','person',NULL,0,NULL,'Spare bike pump',NULL,2,'2026-12-04','2026-12-22','out',NULL,NULL,'387561c3-41d3-48f8-bd67-2e2b68e339b5',1);
CREATE TABLE medical__kit_checks (
    id INTEGER PRIMARY KEY,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    review_status TEXT NOT NULL DEFAULT 'confirmed',
    source TEXT NOT NULL DEFAULT 'person',
    batch_id INTEGER,
    edited_by_person INTEGER NOT NULL DEFAULT 0,
    deleted_at TEXT,
    kit INTEGER REFERENCES medical__kits(id) ON DELETE RESTRICT,
    checked_on TEXT,
    next_check TEXT,
    checked_by INTEGER REFERENCES people__people(id) ON DELETE RESTRICT,
    notes TEXT
, global_id TEXT, row_revision INTEGER NOT NULL DEFAULT 0);
INSERT INTO "medical__kit_checks" VALUES(1,'2026-12-24T20:08:10+00:00','2026-12-24T20:08:10+00:00','confirmed','person',NULL,0,NULL,1,'2026-12-04',NULL,1,'Checked supplies; next check date not chosen yet.','9dff218d-b6d4-47b0-800e-1ed7253c1e73',1);
CREATE TABLE medical__kits (
    id INTEGER PRIMARY KEY,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    review_status TEXT NOT NULL DEFAULT 'confirmed',
    source TEXT NOT NULL DEFAULT 'person',
    batch_id INTEGER,
    edited_by_person INTEGER NOT NULL DEFAULT 0,
    deleted_at TEXT,
    name TEXT,
    place INTEGER REFERENCES stock__places(id) ON DELETE RESTRICT,
    last_checked TEXT,
    next_check TEXT,
    notes TEXT
, kept TEXT, global_id TEXT, row_revision INTEGER NOT NULL DEFAULT 0);
INSERT INTO "medical__kits" VALUES(1,'2026-12-24T20:08:10+00:00','2026-12-24T20:08:10+00:00','confirmed','person',NULL,0,NULL,'Small first aid kit',4,'2026-12-04',NULL,NULL,'home','1d1b0000-8b69-4ec2-ade4-448885e8a03c',1);
CREATE TABLE medical__training (
    id INTEGER PRIMARY KEY,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    review_status TEXT NOT NULL DEFAULT 'confirmed',
    source TEXT NOT NULL DEFAULT 'person',
    batch_id INTEGER,
    edited_by_person INTEGER NOT NULL DEFAULT 0,
    deleted_at TEXT,
    person INTEGER REFERENCES people__people(id) ON DELETE RESTRICT,
    course TEXT,
    provider TEXT,
    completed_on TEXT,
    renew_by TEXT,
    notes TEXT
, global_id TEXT, row_revision INTEGER NOT NULL DEFAULT 0);
CREATE TABLE medicine_doses__doses (
    id INTEGER PRIMARY KEY,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    review_status TEXT NOT NULL DEFAULT 'confirmed',
    source TEXT NOT NULL DEFAULT 'person',
    batch_id INTEGER,
    edited_by_person INTEGER NOT NULL DEFAULT 0,
    deleted_at TEXT,
    recipient INTEGER REFERENCES people__people(id) ON DELETE RESTRICT,
    medication INTEGER REFERENCES people__important_info(id) ON DELETE RESTRICT,
    given_at TEXT,
    given_by INTEGER REFERENCES people__people(id) ON DELETE RESTRICT,
    amount REAL,
    unit TEXT
, global_id TEXT, row_revision INTEGER NOT NULL DEFAULT 0);
CREATE TABLE money__accounts (
    id INTEGER PRIMARY KEY,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    review_status TEXT NOT NULL DEFAULT 'confirmed',
    source TEXT NOT NULL DEFAULT 'person',
    batch_id INTEGER,
    edited_by_person INTEGER NOT NULL DEFAULT 0,
    deleted_at TEXT,
    name TEXT,
    kind TEXT,
    last_digits TEXT,
    currency TEXT,
    starting_balance INTEGER,
    starting_on TEXT,
    status TEXT,
    notes TEXT
, global_id TEXT, row_revision INTEGER NOT NULL DEFAULT 0);
CREATE TABLE money__bank_layouts (
    id INTEGER PRIMARY KEY,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    review_status TEXT NOT NULL DEFAULT 'confirmed',
    source TEXT NOT NULL DEFAULT 'person',
    batch_id INTEGER,
    edited_by_person INTEGER NOT NULL DEFAULT 0,
    deleted_at TEXT,
    account INTEGER REFERENCES money__accounts(id) ON DELETE CASCADE,
    date_column TEXT,
    description_column TEXT,
    amount_column TEXT,
    in_column TEXT,
    out_column TEXT,
    date_order TEXT,
    signs TEXT
, global_id TEXT, row_revision INTEGER NOT NULL DEFAULT 0);
CREATE TABLE money__categories (
    id INTEGER PRIMARY KEY,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    review_status TEXT NOT NULL DEFAULT 'confirmed',
    source TEXT NOT NULL DEFAULT 'person',
    batch_id INTEGER,
    edited_by_person INTEGER NOT NULL DEFAULT 0,
    deleted_at TEXT,
    key TEXT,
    name TEXT,
    archived INTEGER
, global_id TEXT, row_revision INTEGER NOT NULL DEFAULT 0);
CREATE TABLE money__tags (
    id INTEGER PRIMARY KEY,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    review_status TEXT NOT NULL DEFAULT 'confirmed',
    source TEXT NOT NULL DEFAULT 'person',
    batch_id INTEGER,
    edited_by_person INTEGER NOT NULL DEFAULT 0,
    deleted_at TEXT,
    name TEXT
, global_id TEXT, row_revision INTEGER NOT NULL DEFAULT 0);
CREATE TABLE money__transactions (
    id INTEGER PRIMARY KEY,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    review_status TEXT NOT NULL DEFAULT 'confirmed',
    source TEXT NOT NULL DEFAULT 'person',
    batch_id INTEGER,
    edited_by_person INTEGER NOT NULL DEFAULT 0,
    deleted_at TEXT,
    happened_on TEXT,
    account INTEGER REFERENCES money__accounts(id) ON DELETE RESTRICT,
    direction TEXT,
    amount INTEGER,
    payee TEXT,
    category TEXT,
    notes TEXT
, global_id TEXT, row_revision INTEGER NOT NULL DEFAULT 0);
CREATE TABLE money__transactions__tags (
    from_id INTEGER NOT NULL REFERENCES money__transactions(id) ON DELETE CASCADE,
    to_id INTEGER NOT NULL REFERENCES money__tags(id) ON DELETE CASCADE,
    PRIMARY KEY (from_id, to_id)
);
CREATE TABLE money__transfers (
    id INTEGER PRIMARY KEY,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    review_status TEXT NOT NULL DEFAULT 'confirmed',
    source TEXT NOT NULL DEFAULT 'person',
    batch_id INTEGER,
    edited_by_person INTEGER NOT NULL DEFAULT 0,
    deleted_at TEXT,
    happened_on TEXT,
    from_account INTEGER REFERENCES money__accounts(id) ON DELETE RESTRICT,
    to_account INTEGER REFERENCES money__accounts(id) ON DELETE RESTRICT,
    amount INTEGER,
    notes TEXT
, global_id TEXT, row_revision INTEGER NOT NULL DEFAULT 0);
CREATE TABLE people__important_info (
    id INTEGER PRIMARY KEY,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    review_status TEXT NOT NULL DEFAULT 'confirmed',
    source TEXT NOT NULL DEFAULT 'person',
    batch_id INTEGER,
    edited_by_person INTEGER NOT NULL DEFAULT 0,
    deleted_at TEXT,
    person INTEGER REFERENCES people__people(id) ON DELETE CASCADE,
    kind TEXT,
    detail TEXT
, global_id TEXT, row_revision INTEGER NOT NULL DEFAULT 0);
INSERT INTO "people__important_info" VALUES(1,'2026-12-24T20:08:10+00:00','2026-12-24T20:08:10+00:00','confirmed','person',NULL,0,NULL,1,'dietary','Coeliac disease: strictly gluten free.','12e6cc2f-3858-49fb-9da1-612f3b5298e5',0);
CREATE TABLE people__people (
    id INTEGER PRIMARY KEY,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    review_status TEXT NOT NULL DEFAULT 'confirmed',
    source TEXT NOT NULL DEFAULT 'person',
    batch_id INTEGER,
    edited_by_person INTEGER NOT NULL DEFAULT 0,
    deleted_at TEXT,
    name TEXT,
    lives_here INTEGER,
    relationship TEXT,
    phone TEXT,
    other_phone TEXT,
    email TEXT,
    address TEXT,
    birthday TEXT,
    notes TEXT
, global_id TEXT, row_revision INTEGER NOT NULL DEFAULT 0);
INSERT INTO "people__people" VALUES(1,'2026-12-24T20:08:10+00:00','2026-12-24T20:08:10+00:00','confirmed','person',NULL,1,NULL,'Sam Taylor',1,'other','07700 900123',NULL,'sam.taylor@example.com',NULL,'1993-07-25','Works at Initech. In the office on Tuesdays and Thursdays, at home otherwise.','ef62a53b-8a9a-4e7e-b17e-b25fdc75df46',2);
INSERT INTO "people__people" VALUES(2,'2026-12-24T20:08:10+00:00','2026-12-24T20:08:10+00:00','confirmed','person',NULL,0,NULL,'Chris Taylor',0,'family',NULL,NULL,NULL,'Leeds',NULL,'Sam''s brother. Number still to add.','3e17cee6-e7c7-4919-8ef9-e5f00f17641b',1);
INSERT INTO "people__people" VALUES(3,'2026-12-24T20:08:10+00:00','2026-12-24T20:08:10+00:00','confirmed','person',NULL,0,NULL,'Priya Shah',0,'friend','07700 900456',NULL,'priya.shah@example.com',NULL,NULL,'Lives two streets away. Has a spare key.','232954b3-f4ae-487e-a743-596cd57da16f',1);
INSERT INTO "people__people" VALUES(4,'2026-12-24T20:08:10+00:00','2026-12-24T20:08:10+00:00','confirmed','person',NULL,0,NULL,'Mr Okafor',0,'neighbour','020 7946 0123',NULL,NULL,'Flat 4, downstairs',NULL,NULL,'dfccad67-c145-414e-8518-edc0aa674a92',1);
INSERT INTO "people__people" VALUES(5,'2026-12-24T20:08:10+00:00','2026-12-24T20:08:10+00:00','confirmed','person',NULL,0,NULL,'Northgate Lettings',0,'professional','0161 496 0000',NULL,NULL,NULL,NULL,'Landlord''s agent. Emergency repairs line, day or night.','dcaadea7-894a-4833-8930-51f9a8da308e',1);
INSERT INTO "people__people" VALUES(6,'2026-12-24T20:08:10+00:00','2026-12-24T20:08:10+00:00','confirmed','person',NULL,0,NULL,'Initech',0,'professional','0161 496 0500',NULL,NULL,NULL,NULL,'Sam''s work.','0d36ed67-b2e9-4a58-9bc1-a94f0f0ad228',1);
INSERT INTO "people__people" VALUES(7,'2026-12-24T20:08:10+00:00','2026-12-24T20:08:10+00:00','confirmed','person',NULL,0,NULL,'Example Water UK',0,NULL,'07700 900790',NULL,NULL,NULL,NULL,NULL,'e0220f1e-6a04-40b3-ae0c-edb825e30e3a',1);
INSERT INTO "people__people" VALUES(8,'2026-12-24T20:08:10+00:00','2026-12-24T20:08:10+00:00','confirmed','person',NULL,0,NULL,'Example Water Faults UK',0,NULL,'07700 900791',NULL,NULL,NULL,NULL,NULL,'001f458c-2f6d-4629-8fe8-1b21ee540e89',1);
CREATE TABLE people__roles (
    id INTEGER PRIMARY KEY,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    review_status TEXT NOT NULL DEFAULT 'confirmed',
    source TEXT NOT NULL DEFAULT 'person',
    batch_id INTEGER,
    edited_by_person INTEGER NOT NULL DEFAULT 0,
    deleted_at TEXT,
    person INTEGER REFERENCES people__people(id) ON DELETE CASCADE,
    role TEXT,
    priority INTEGER,
    notes TEXT
, global_id TEXT, row_revision INTEGER NOT NULL DEFAULT 0);
INSERT INTO "people__roles" VALUES(1,'2026-12-24T20:08:10+00:00','2026-12-24T20:08:10+00:00','confirmed','person',NULL,0,NULL,2,'emergency_contact',1,NULL,'92866af7-c999-42eb-a873-29083e4a090d',1);
INSERT INTO "people__roles" VALUES(2,'2026-12-24T20:08:10+00:00','2026-12-24T20:08:10+00:00','confirmed','person',NULL,0,NULL,3,'key_holder',2,NULL,'f83667a2-e164-427b-a8d7-ee0cb4506d74',1);
INSERT INTO "people__roles" VALUES(3,'2026-12-24T20:08:10+00:00','2026-12-24T20:08:10+00:00','confirmed','person',NULL,0,NULL,4,'neighbour',3,NULL,'322c48cb-ff6f-47d0-a028-cd6439d55c61',1);
INSERT INTO "people__roles" VALUES(4,'2026-12-24T20:08:10+00:00','2026-12-24T20:08:10+00:00','confirmed','person',NULL,0,NULL,5,'other',4,'Landlord: leaks, heating, broken locks.','a7486001-7a69-4cf2-88f0-86cf3378c5b9',1);
INSERT INTO "people__roles" VALUES(5,'2026-12-24T20:08:10+00:00','2026-12-24T20:08:10+00:00','confirmed','person',NULL,0,NULL,6,'workplace',5,NULL,'31c60925-6e2b-42ed-9940-4035234c2949',1);
CREATE TABLE pet_feeding__complete_weeks (
    id INTEGER PRIMARY KEY,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    review_status TEXT NOT NULL DEFAULT 'confirmed',
    source TEXT NOT NULL DEFAULT 'person',
    batch_id INTEGER,
    edited_by_person INTEGER NOT NULL DEFAULT 0,
    deleted_at TEXT,
    pet INTEGER REFERENCES pets__pets(id) ON DELETE CASCADE,
    week_of TEXT
, global_id TEXT, row_revision INTEGER NOT NULL DEFAULT 0);
CREATE TABLE pet_feeding__servings (
    id INTEGER PRIMARY KEY,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    review_status TEXT NOT NULL DEFAULT 'confirmed',
    source TEXT NOT NULL DEFAULT 'person',
    batch_id INTEGER,
    edited_by_person INTEGER NOT NULL DEFAULT 0,
    deleted_at TEXT,
    pet INTEGER REFERENCES pets__pets(id) ON DELETE RESTRICT,
    given_at TEXT,
    kind TEXT,
    bowl TEXT,
    food TEXT,
    amount REAL,
    unit TEXT,
    notes TEXT
, global_id TEXT, row_revision INTEGER NOT NULL DEFAULT 0);
CREATE TABLE pets__given (
    id INTEGER PRIMARY KEY,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    review_status TEXT NOT NULL DEFAULT 'confirmed',
    source TEXT NOT NULL DEFAULT 'person',
    batch_id INTEGER,
    edited_by_person INTEGER NOT NULL DEFAULT 0,
    deleted_at TEXT,
    treatment INTEGER REFERENCES pets__treatments(id) ON DELETE CASCADE,
    given_on TEXT,
    notes TEXT
, global_id TEXT, row_revision INTEGER NOT NULL DEFAULT 0);
CREATE TABLE pets__pets (
    id INTEGER PRIMARY KEY,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    review_status TEXT NOT NULL DEFAULT 'confirmed',
    source TEXT NOT NULL DEFAULT 'person',
    batch_id INTEGER,
    edited_by_person INTEGER NOT NULL DEFAULT 0,
    deleted_at TEXT,
    name TEXT,
    species TEXT,
    breed TEXT,
    birthday TEXT,
    microchip TEXT,
    owner INTEGER REFERENCES people__people(id) ON DELETE SET NULL,
    vet INTEGER REFERENCES people__people(id) ON DELETE SET NULL,
    vaccinations_due TEXT,
    notes TEXT
, global_id TEXT, row_revision INTEGER NOT NULL DEFAULT 0);
CREATE TABLE pets__treatments (
    id INTEGER PRIMARY KEY,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    review_status TEXT NOT NULL DEFAULT 'confirmed',
    source TEXT NOT NULL DEFAULT 'person',
    batch_id INTEGER,
    edited_by_person INTEGER NOT NULL DEFAULT 0,
    deleted_at TEXT,
    pet INTEGER REFERENCES pets__pets(id) ON DELETE CASCADE,
    name TEXT,
    kind TEXT,
    dose TEXT,
    every_days INTEGER,
    next_due TEXT,
    notes TEXT
, global_id TEXT, row_revision INTEGER NOT NULL DEFAULT 0);
CREATE TABLE pets__vet_visits (
    id INTEGER PRIMARY KEY,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    review_status TEXT NOT NULL DEFAULT 'confirmed',
    source TEXT NOT NULL DEFAULT 'person',
    batch_id INTEGER,
    edited_by_person INTEGER NOT NULL DEFAULT 0,
    deleted_at TEXT,
    pet INTEGER REFERENCES pets__pets(id) ON DELETE CASCADE,
    day TEXT,
    vet INTEGER REFERENCES people__people(id) ON DELETE SET NULL,
    reason TEXT,
    cost INTEGER,
    notes TEXT
, global_id TEXT, row_revision INTEGER NOT NULL DEFAULT 0);
CREATE TABLE pets__weigh_ins (
    id INTEGER PRIMARY KEY,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    review_status TEXT NOT NULL DEFAULT 'confirmed',
    source TEXT NOT NULL DEFAULT 'person',
    batch_id INTEGER,
    edited_by_person INTEGER NOT NULL DEFAULT 0,
    deleted_at TEXT,
    pet INTEGER REFERENCES pets__pets(id) ON DELETE CASCADE,
    day TEXT,
    weight REAL,
    notes TEXT
, global_id TEXT, row_revision INTEGER NOT NULL DEFAULT 0);
CREATE TABLE readiness__answers (
    id INTEGER PRIMARY KEY,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    review_status TEXT NOT NULL DEFAULT 'confirmed',
    source TEXT NOT NULL DEFAULT 'person',
    batch_id INTEGER,
    edited_by_person INTEGER NOT NULL DEFAULT 0,
    deleted_at TEXT,
    prompt TEXT,
    answer TEXT,
    answered_on TEXT,
    review_on TEXT,
    note TEXT,
    record TEXT,
    record_check TEXT
, global_id TEXT, row_revision INTEGER NOT NULL DEFAULT 0);
INSERT INTO "readiness__answers" VALUES(1,'2026-12-24T20:08:10+00:00','2026-12-24T20:08:10+00:00','confirmed','person',NULL,0,NULL,'storm-storm-alerts','not_yet','2026-12-24','2027-01-23','Choose a local warning source.',NULL,NULL,'63c4219a-72a2-4bca-a353-0ab362052fe1',1);
INSERT INTO "readiness__answers" VALUES(2,'2026-12-24T20:08:10+00:00','2026-12-24T20:08:10+00:00','confirmed','person',NULL,0,NULL,'leaving-contact-away','not_yet','2026-12-20','2027-01-19','Chris is the contact, but his phone number still needs adding.',NULL,NULL,'859480ec-7792-411d-8e91-60e900c16180',1);
CREATE TABLE readiness__drill_runs (
    id INTEGER PRIMARY KEY,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    review_status TEXT NOT NULL DEFAULT 'confirmed',
    source TEXT NOT NULL DEFAULT 'person',
    batch_id INTEGER,
    edited_by_person INTEGER NOT NULL DEFAULT 0,
    deleted_at TEXT,
    scenario TEXT,
    scenario_version INTEGER,
    started_on TEXT,
    practised_on TEXT,
    review_on TEXT,
    status TEXT
, global_id TEXT, row_revision INTEGER NOT NULL DEFAULT 0);
INSERT INTO "readiness__drill_runs" VALUES(1,'2026-12-24T20:08:10+00:00','2026-12-24T20:08:10+00:00','confirmed','person',NULL,0,NULL,'bedroom-fire-night',1,'2026-12-23','2026-12-23','2027-12-23','practised','7ffe8442-b490-4322-9cc4-419e05dc9e1b',1);
CREATE TABLE readiness__drill_steps (
    id INTEGER PRIMARY KEY,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    review_status TEXT NOT NULL DEFAULT 'confirmed',
    source TEXT NOT NULL DEFAULT 'person',
    batch_id INTEGER,
    edited_by_person INTEGER NOT NULL DEFAULT 0,
    deleted_at TEXT,
    run INTEGER REFERENCES readiness__drill_runs(id) ON DELETE CASCADE,
    step TEXT,
    choice TEXT,
    own_words TEXT,
    record TEXT,
    record_check TEXT
, global_id TEXT, row_revision INTEGER NOT NULL DEFAULT 0);
CREATE TABLE routines__routines (
    id INTEGER PRIMARY KEY,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    review_status TEXT NOT NULL DEFAULT 'confirmed',
    source TEXT NOT NULL DEFAULT 'person',
    batch_id INTEGER,
    edited_by_person INTEGER NOT NULL DEFAULT 0,
    deleted_at TEXT,
    name TEXT,
    place INTEGER REFERENCES stock__places(id) ON DELETE SET NULL,
    who INTEGER REFERENCES people__people(id) ON DELETE SET NULL,
    repeat_count INTEGER,
    repeat_unit TEXT,
    first_due TEXT,
    next_due TEXT,
    last_done TEXT,
    paused INTEGER,
    notes TEXT
, global_id TEXT, row_revision INTEGER NOT NULL DEFAULT 0);
INSERT INTO "routines__routines" VALUES(1,'2026-12-24T20:08:10+00:00','2026-12-24T20:08:10+00:00','confirmed','person',NULL,0,NULL,'Water the windowsill herbs',8,NULL,3,'days','2026-12-25','2026-12-25',NULL,0,NULL,'e4b96fff-af14-4c24-a3ca-8f120a96bdd2',1);
INSERT INTO "routines__routines" VALUES(2,'2026-12-24T20:08:10+00:00','2026-12-24T20:08:10+00:00','confirmed','person',NULL,0,NULL,'Defrost the freezer',1,NULL,NULL,NULL,NULL,NULL,NULL,0,NULL,'0ce6cf9b-4365-4292-88b4-6a9ea774b33c',1);
CREATE TABLE routines__times (
    id INTEGER PRIMARY KEY,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    review_status TEXT NOT NULL DEFAULT 'confirmed',
    source TEXT NOT NULL DEFAULT 'person',
    batch_id INTEGER,
    edited_by_person INTEGER NOT NULL DEFAULT 0,
    deleted_at TEXT,
    routine INTEGER REFERENCES routines__routines(id) ON DELETE CASCADE,
    outcome TEXT,
    planned_for TEXT,
    done_on TEXT,
    done_by INTEGER REFERENCES people__people(id) ON DELETE SET NULL,
    notes TEXT
, global_id TEXT, row_revision INTEGER NOT NULL DEFAULT 0);
CREATE TABLE stock__connections (
    id INTEGER PRIMARY KEY,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    review_status TEXT NOT NULL DEFAULT 'confirmed',
    source TEXT NOT NULL DEFAULT 'person',
    batch_id INTEGER,
    edited_by_person INTEGER NOT NULL DEFAULT 0,
    deleted_at TEXT,
    place INTEGER REFERENCES stock__places(id) ON DELETE CASCADE,
    connects_to INTEGER REFERENCES stock__places(id) ON DELETE CASCADE,
    kind TEXT,
    notes TEXT
, destination TEXT, global_id TEXT, row_revision INTEGER NOT NULL DEFAULT 0);
INSERT INTO "stock__connections" VALUES(1,'2026-12-24T20:08:10+00:00','2026-12-24T20:08:10+00:00','confirmed','person',NULL,0,NULL,2,1,'door',NULL,NULL,'2d3029cc-da21-4998-8b2c-141437533a71',1);
INSERT INTO "stock__connections" VALUES(2,'2026-12-24T20:08:10+00:00','2026-12-24T20:08:10+00:00','confirmed','person',NULL,0,NULL,2,3,'outside_door','Front door.',NULL,'895db748-9088-4945-95cd-f3115976377d',1);
CREATE TABLE stock__items (
    id INTEGER PRIMARY KEY,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    review_status TEXT NOT NULL DEFAULT 'confirmed',
    source TEXT NOT NULL DEFAULT 'person',
    batch_id INTEGER,
    edited_by_person INTEGER NOT NULL DEFAULT 0,
    deleted_at TEXT,
    name TEXT,
    category TEXT,
    quantity REAL,
    unit TEXT,
    minimum REAL,
    place INTEGER REFERENCES stock__places(id) ON DELETE RESTRICT,
    expires TEXT,
    notes TEXT
, drinking INTEGER, global_id TEXT, row_revision INTEGER NOT NULL DEFAULT 0);
INSERT INTO "stock__items" VALUES(1,'2026-12-24T20:08:10+00:00','2026-12-24T20:08:10+00:00','confirmed','person',NULL,0,NULL,'Bottled water (6 x 2 L)','water',12.0,'litres',9.0,NULL,'2027-08-21',NULL,1,'c55adf5a-3783-407a-b0b2-66a7f56f977b',2);
INSERT INTO "stock__items" VALUES(2,'2026-12-24T20:08:10+00:00','2026-12-24T20:08:10+00:00','confirmed','person',NULL,0,NULL,'Distilled water (for the iron)','water',1.0,'litres',NULL,NULL,NULL,'For the steam iron. Not for drinking.',0,'e2818b09-f9f9-4a1d-b7a9-ace75c53e3f3',1);
INSERT INTO "stock__items" VALUES(3,'2026-12-24T20:08:10+00:00','2026-12-24T20:08:10+00:00','confirmed','person',NULL,0,NULL,'Gluten-free pasta','pantry',2.0,'packs',2.0,NULL,'2027-06-22',NULL,NULL,'5f9aa22c-d7bd-466b-9ef9-b224247163e4',1);
INSERT INTO "stock__items" VALUES(4,'2026-12-24T20:08:10+00:00','2026-12-24T20:08:10+00:00','confirmed','person',NULL,0,NULL,'Tinned soup','pantry',3.0,'tins',4.0,NULL,'2027-11-09',NULL,NULL,'b2bf24ea-d028-4012-943c-100dcecec8ca',2);
INSERT INTO "stock__items" VALUES(5,'2026-12-24T20:08:10+00:00','2026-12-24T20:08:10+00:00','confirmed','person',NULL,0,NULL,'Oat milk','pantry',2.0,'cartons',1.0,NULL,'2026-12-30',NULL,NULL,'72dc9056-c289-4934-82dd-815c04cdc17c',2);
INSERT INTO "stock__items" VALUES(6,'2026-12-24T20:08:10+00:00','2026-12-24T20:08:10+00:00','confirmed','person',NULL,0,NULL,'Paracetamol','first_aid',1.0,'packs',1.0,NULL,'2027-05-23',NULL,NULL,'d69f5f5a-b4c5-4200-b744-8603247e62eb',1);
INSERT INTO "stock__items" VALUES(7,'2026-12-24T20:08:10+00:00','2026-12-24T20:08:10+00:00','confirmed','person',NULL,0,NULL,'Plasters','first_aid',20.0,'plasters',NULL,NULL,NULL,NULL,NULL,'fcf9e433-1cc0-4ff8-8b7f-7df63713f4ae',1);
INSERT INTO "stock__items" VALUES(8,'2026-12-24T20:08:10+00:00','2026-12-24T20:08:10+00:00','confirmed','person',NULL,0,NULL,'Torch','power',1.0,'torches',1.0,NULL,NULL,NULL,NULL,'3d7f64c1-786c-4063-bcdd-bac8091673b9',1);
INSERT INTO "stock__items" VALUES(9,'2026-12-24T20:08:10+00:00','2026-12-24T20:08:10+00:00','confirmed','person',NULL,0,NULL,'AA batteries','power',2.0,'batteries',4.0,NULL,NULL,NULL,NULL,'dda71f28-17bb-4646-9983-edebc6bfbe5d',1);
INSERT INTO "stock__items" VALUES(10,'2026-12-24T20:08:10+00:00','2026-12-24T20:08:10+00:00','confirmed','person',NULL,0,NULL,'Washing-up liquid','cleaning',1.0,'bottles',1.0,NULL,NULL,NULL,NULL,'88ed3ad1-29f5-4c0b-9afe-52a4af8a355f',1);
INSERT INTO "stock__items" VALUES(11,'2026-12-24T20:08:10+00:00','2026-12-24T20:08:10+00:00','confirmed','person',NULL,0,NULL,'Bike inner tube','other',1.0,'tubes',1.0,NULL,NULL,NULL,NULL,'1abf6458-2d9d-4733-a0ae-8b6b39234c9e',1);
INSERT INTO "stock__items" VALUES(12,'2026-12-24T20:08:10+00:00','2026-12-24T20:08:10+00:00','confirmed','person',NULL,0,NULL,'Picture hooks','hardware',1.0,'packs',NULL,NULL,NULL,NULL,NULL,'e1247274-ae30-456b-85a8-0412817731b5',1);
CREATE TABLE stock__lots (
    id INTEGER PRIMARY KEY,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    review_status TEXT NOT NULL DEFAULT 'confirmed',
    source TEXT NOT NULL DEFAULT 'person',
    batch_id INTEGER,
    edited_by_person INTEGER NOT NULL DEFAULT 0,
    deleted_at TEXT,
    item INTEGER REFERENCES stock__items(id) ON DELETE CASCADE,
    quantity REAL,
    expires TEXT,
    place INTEGER REFERENCES stock__places(id) ON DELETE RESTRICT,
    notes TEXT
, global_id TEXT, row_revision INTEGER NOT NULL DEFAULT 0);
INSERT INTO "stock__lots" VALUES(1,'2026-12-24T20:08:10+00:00','2026-12-24T20:08:10+00:00','confirmed','person',NULL,1,NULL,1,12.0,'2027-08-21',6,NULL,'1458ee0b-0ee6-4829-906e-db1358a8d0bb',2);
INSERT INTO "stock__lots" VALUES(2,'2026-12-24T20:08:10+00:00','2026-12-24T20:08:10+00:00','confirmed','person',NULL,0,NULL,2,1.0,NULL,5,NULL,'56122678-6abc-4358-984c-7a5c6a01e6a9',1);
INSERT INTO "stock__lots" VALUES(3,'2026-12-24T20:08:10+00:00','2026-12-24T20:08:10+00:00','confirmed','person',NULL,0,NULL,3,2.0,'2027-06-22',4,NULL,'6d36bc0b-fbc6-4e37-b520-57dfddda4541',1);
INSERT INTO "stock__lots" VALUES(4,'2026-12-24T20:08:10+00:00','2026-12-24T20:08:10+00:00','confirmed','person',NULL,1,NULL,4,3.0,'2027-11-09',4,NULL,'6cb4934e-2bfb-4f72-bbd7-f18e0ec561d5',2);
INSERT INTO "stock__lots" VALUES(5,'2026-12-24T20:08:10+00:00','2026-12-24T20:08:10+00:00','confirmed','person',NULL,1,NULL,5,2.0,'2026-12-30',4,NULL,'f7b1f22e-383f-4124-b380-dcc9ab988c35',2);
INSERT INTO "stock__lots" VALUES(6,'2026-12-24T20:08:10+00:00','2026-12-24T20:08:10+00:00','confirmed','person',NULL,0,NULL,6,1.0,'2027-05-23',4,NULL,'df988147-7032-43fb-b570-f11a705aca7f',1);
INSERT INTO "stock__lots" VALUES(7,'2026-12-24T20:08:10+00:00','2026-12-24T20:08:10+00:00','confirmed','person',NULL,0,NULL,7,20.0,NULL,4,NULL,'1d79623c-3a31-40df-aa29-37f1f8be6799',1);
INSERT INTO "stock__lots" VALUES(8,'2026-12-24T20:08:10+00:00','2026-12-24T20:08:10+00:00','confirmed','person',NULL,0,NULL,8,1.0,NULL,6,NULL,'54e3e18a-377d-448d-930a-40aa41f5cf44',1);
INSERT INTO "stock__lots" VALUES(9,'2026-12-24T20:08:10+00:00','2026-12-24T20:08:10+00:00','confirmed','person',NULL,0,NULL,9,2.0,NULL,6,NULL,'a15562a9-ebc1-40c1-ad35-ffd09f0ee2b9',1);
INSERT INTO "stock__lots" VALUES(10,'2026-12-24T20:08:10+00:00','2026-12-24T20:08:10+00:00','confirmed','person',NULL,0,NULL,10,1.0,NULL,5,NULL,'eedc9321-f69e-40ad-9f93-5ceba00f4256',1);
INSERT INTO "stock__lots" VALUES(11,'2026-12-24T20:08:10+00:00','2026-12-24T20:08:10+00:00','confirmed','person',NULL,0,NULL,11,1.0,NULL,7,NULL,'f623708d-9ed1-4106-adbb-de4f54431f53',1);
INSERT INTO "stock__lots" VALUES(12,'2026-12-24T20:08:10+00:00','2026-12-24T20:08:10+00:00','confirmed','person',NULL,0,NULL,12,1.0,NULL,6,NULL,'edef64f3-48c7-4cef-b70b-1f51f9b6480f',1);
CREATE TABLE stock__movements (
    id INTEGER PRIMARY KEY,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    review_status TEXT NOT NULL DEFAULT 'confirmed',
    source TEXT NOT NULL DEFAULT 'person',
    batch_id INTEGER,
    edited_by_person INTEGER NOT NULL DEFAULT 0,
    deleted_at TEXT,
    item INTEGER REFERENCES stock__items(id) ON DELETE CASCADE,
    reason TEXT,
    amount REAL,
    happened_on TEXT,
    notes TEXT
, lot INTEGER REFERENCES stock__lots(id) ON DELETE SET NULL, expires TEXT, place INTEGER REFERENCES stock__places(id) ON DELETE SET NULL, price INTEGER, price_basis TEXT, paid_total INTEGER, currency TEXT, global_id TEXT, row_revision INTEGER NOT NULL DEFAULT 0);
INSERT INTO "stock__movements" VALUES(1,'2026-12-24T20:08:10+00:00','2026-12-24T20:08:10+00:00','confirmed','person',NULL,0,NULL,1,'bought',12.0,'2026-12-16','After the storm warning on the news.',1,NULL,NULL,NULL,NULL,NULL,NULL,'38b845d8-3ed9-4e4c-b549-70768d7cecd5',1);
INSERT INTO "stock__movements" VALUES(2,'2026-12-24T20:08:10+00:00','2026-12-24T20:08:10+00:00','confirmed','person',NULL,0,NULL,4,'used',1.0,'2026-12-21',NULL,4,NULL,NULL,NULL,NULL,NULL,NULL,'0355f6b5-4818-4ad6-b9e2-0fd64747d2fb',1);
INSERT INTO "stock__movements" VALUES(3,'2026-12-24T20:08:10+00:00','2026-12-24T20:08:10+00:00','confirmed','person',NULL,0,NULL,5,'bought',2.0,'2026-12-23',NULL,5,NULL,NULL,165,'each',330,'GBP','f2d61ec3-9231-4f0b-a985-f6cd4e8ae352',1);
CREATE TABLE stock__places (
    id INTEGER PRIMARY KEY,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    review_status TEXT NOT NULL DEFAULT 'confirmed',
    source TEXT NOT NULL DEFAULT 'person',
    batch_id INTEGER,
    edited_by_person INTEGER NOT NULL DEFAULT 0,
    deleted_at TEXT,
    name TEXT,
    notes TEXT
, inside INTEGER REFERENCES stock__places(id) ON DELETE RESTRICT, floor TEXT, sleeping INTEGER, window_exit INTEGER, global_id TEXT, row_revision INTEGER NOT NULL DEFAULT 0);
INSERT INTO "stock__places" VALUES(1,'2026-12-24T20:08:10+00:00','2026-12-24T20:08:10+00:00','confirmed','person',NULL,0,NULL,'Kitchen',NULL,NULL,NULL,NULL,NULL,'9c6a1a79-38c9-4489-a170-1b2af99af5c7',1);
INSERT INTO "stock__places" VALUES(2,'2026-12-24T20:08:10+00:00','2026-12-24T20:08:10+00:00','confirmed','person',NULL,0,NULL,'Hall',NULL,NULL,NULL,NULL,NULL,'ec946136-ba38-4610-b1f6-ebe6ba928591',1);
INSERT INTO "stock__places" VALUES(3,'2026-12-24T20:08:10+00:00','2026-12-24T20:08:10+00:00','confirmed','person',NULL,0,NULL,'Outside',NULL,NULL,NULL,NULL,NULL,'5aba11a8-d557-4720-905e-941cc083adc9',1);
INSERT INTO "stock__places" VALUES(4,'2026-12-24T20:08:10+00:00','2026-12-24T20:08:10+00:00','confirmed','person',NULL,0,NULL,'Kitchen cupboard',NULL,1,NULL,NULL,NULL,'612c57d4-49ac-4e45-a31e-749b0c600319',1);
INSERT INTO "stock__places" VALUES(5,'2026-12-24T20:08:10+00:00','2026-12-24T20:08:10+00:00','confirmed','person',NULL,0,NULL,'Under the sink',NULL,1,NULL,NULL,NULL,'211ebadc-02eb-474a-aed0-a431d2b4e4f7',1);
INSERT INTO "stock__places" VALUES(6,'2026-12-24T20:08:10+00:00','2026-12-24T20:08:10+00:00','confirmed','person',NULL,0,NULL,'Hall cupboard','Next to the boiler.',2,NULL,NULL,NULL,'3311589e-bf75-40da-8415-c195b403546f',1);
INSERT INTO "stock__places" VALUES(7,'2026-12-24T20:08:10+00:00','2026-12-24T20:08:10+00:00','confirmed','person',NULL,0,NULL,'Bike shed',NULL,3,NULL,NULL,NULL,'13a9f718-b446-47df-a635-66d9afcc3f83',1);
INSERT INTO "stock__places" VALUES(8,'2026-12-24T20:08:10+00:00','2026-12-24T20:08:10+00:00','confirmed','person',NULL,0,NULL,'Windowsill',NULL,1,NULL,NULL,NULL,'b634951f-91a2-45be-b495-4376d546dee5',1);
CREATE TABLE stock__refunds (
    id INTEGER PRIMARY KEY,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    review_status TEXT NOT NULL DEFAULT 'confirmed',
    source TEXT NOT NULL DEFAULT 'person',
    batch_id INTEGER,
    edited_by_person INTEGER NOT NULL DEFAULT 0,
    deleted_at TEXT,
    movement INTEGER REFERENCES stock__movements(id) ON DELETE RESTRICT,
    happened_on TEXT,
    amount INTEGER,
    currency TEXT,
    over_paid INTEGER,
    notes TEXT
, global_id TEXT, row_revision INTEGER NOT NULL DEFAULT 0);
CREATE TABLE utilities__services (
    id INTEGER PRIMARY KEY,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    review_status TEXT NOT NULL DEFAULT 'confirmed',
    source TEXT NOT NULL DEFAULT 'person',
    batch_id INTEGER,
    edited_by_person INTEGER NOT NULL DEFAULT 0,
    deleted_at TEXT,
    name TEXT,
    kind TEXT,
    provider INTEGER REFERENCES people__people(id) ON DELETE SET NULL,
    fault_contact INTEGER REFERENCES people__people(id) ON DELETE SET NULL,
    account_number TEXT,
    meter INTEGER REFERENCES home_layout__meters(id) ON DELETE SET NULL,
    notes TEXT
, account_last4 TEXT, global_id TEXT, row_revision INTEGER NOT NULL DEFAULT 0);
INSERT INTO "utilities__services" VALUES(1,'2026-12-24T20:08:10+00:00','2026-12-24T20:08:10+00:00','confirmed','person',NULL,0,NULL,'Flat water','water',7,8,NULL,1,NULL,'••••0103','3f8e9892-4964-4e54-84e3-4c6bd77e45df',1);
CREATE TABLE vehicle_running__estimates (
    id INTEGER PRIMARY KEY,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    review_status TEXT NOT NULL DEFAULT 'confirmed',
    source TEXT NOT NULL DEFAULT 'person',
    batch_id INTEGER,
    edited_by_person INTEGER NOT NULL DEFAULT 0,
    deleted_at TEXT,
    service INTEGER REFERENCES vehicles__services(id) ON DELETE RESTRICT,
    kind TEXT,
    provider INTEGER REFERENCES people__people(id) ON DELETE SET NULL,
    quoted_on TEXT,
    amount INTEGER,
    good_until TEXT,
    scope TEXT,
    notes TEXT
, global_id TEXT, row_revision INTEGER NOT NULL DEFAULT 0);
INSERT INTO "vehicle_running__estimates" VALUES(1,'2026-12-24T20:08:10+00:00','2026-12-24T20:08:10+00:00','confirmed','person',NULL,0,NULL,1,'other',NULL,'2026-12-20',5500,NULL,NULL,NULL,'93995f2e-4ad1-4219-9152-51dfcfae4f3b',1);
CREATE TABLE vehicle_running__readings (
    id INTEGER PRIMARY KEY,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    review_status TEXT NOT NULL DEFAULT 'confirmed',
    source TEXT NOT NULL DEFAULT 'person',
    batch_id INTEGER,
    edited_by_person INTEGER NOT NULL DEFAULT 0,
    deleted_at TEXT,
    vehicle INTEGER REFERENCES vehicles__vehicles(id) ON DELETE RESTRICT,
    read_at TEXT,
    distance INTEGER,
    unit TEXT,
    notes TEXT
, global_id TEXT, row_revision INTEGER NOT NULL DEFAULT 0);
INSERT INTO "vehicle_running__readings" VALUES(1,'2026-12-24T20:08:10+00:00','2026-12-24T20:08:10+00:00','confirmed','person',NULL,0,NULL,1,'2026-12-23T17:00:00',70200,'mi',NULL,'e6132f30-d4ab-4adc-8b2f-dd5e31d9a473',1);
CREATE TABLE vehicles__insurance (
    id INTEGER PRIMARY KEY,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    review_status TEXT NOT NULL DEFAULT 'confirmed',
    source TEXT NOT NULL DEFAULT 'person',
    batch_id INTEGER,
    edited_by_person INTEGER NOT NULL DEFAULT 0,
    deleted_at TEXT,
    vehicle INTEGER REFERENCES vehicles__vehicles(id) ON DELETE CASCADE,
    name TEXT,
    renew_by TEXT,
    notes TEXT
, global_id TEXT, row_revision INTEGER NOT NULL DEFAULT 0);
CREATE TABLE vehicles__services (
    id INTEGER PRIMARY KEY,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    review_status TEXT NOT NULL DEFAULT 'confirmed',
    source TEXT NOT NULL DEFAULT 'person',
    batch_id INTEGER,
    edited_by_person INTEGER NOT NULL DEFAULT 0,
    deleted_at TEXT,
    vehicle INTEGER REFERENCES vehicles__vehicles(id) ON DELETE CASCADE,
    name TEXT,
    last_done TEXT,
    next_due TEXT,
    notes TEXT
, global_id TEXT, row_revision INTEGER NOT NULL DEFAULT 0);
INSERT INTO "vehicles__services" VALUES(1,'2026-12-24T20:08:10+00:00','2026-12-24T20:08:10+00:00','confirmed','person',NULL,0,NULL,1,'MOT test','2026-01-13','2027-01-13',NULL,'b54cfb8b-f534-4a52-a67d-2f05afd83c9c',1);
CREATE TABLE vehicles__vehicles (
    id INTEGER PRIMARY KEY,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    review_status TEXT NOT NULL DEFAULT 'confirmed',
    source TEXT NOT NULL DEFAULT 'person',
    batch_id INTEGER,
    edited_by_person INTEGER NOT NULL DEFAULT 0,
    deleted_at TEXT,
    name TEXT,
    registration TEXT,
    registration_due TEXT,
    roadside_contact INTEGER REFERENCES people__people(id) ON DELETE SET NULL,
    parked_at INTEGER REFERENCES stock__places(id) ON DELETE RESTRICT,
    emergency_kit INTEGER REFERENCES stock__items(id) ON DELETE SET NULL,
    notes TEXT
, global_id TEXT, row_revision INTEGER NOT NULL DEFAULT 0);
INSERT INTO "vehicles__vehicles" VALUES(1,'2026-12-24T20:08:10+00:00','2026-12-24T20:08:10+00:00','confirmed','person',NULL,0,NULL,'Small car',NULL,'2027-04-13',NULL,NULL,NULL,'Parked on the street outside the flats.','7193700c-54a8-4d01-b6c9-d40b3e881ec0',1);
CREATE TABLE wine__bottles (
    id INTEGER PRIMARY KEY,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    review_status TEXT NOT NULL DEFAULT 'confirmed',
    source TEXT NOT NULL DEFAULT 'person',
    batch_id INTEGER,
    edited_by_person INTEGER NOT NULL DEFAULT 0,
    deleted_at TEXT,
    wine INTEGER REFERENCES wine__wines(id) ON DELETE RESTRICT,
    quantity INTEGER,
    place TEXT,
    bought_on TEXT,
    price INTEGER
, global_id TEXT, row_revision INTEGER NOT NULL DEFAULT 0);
INSERT INTO "wine__bottles" VALUES(1,'2026-12-24T20:08:10+00:00','2026-12-24T20:08:10+00:00','confirmed','person',NULL,0,NULL,1,1,'Kitchen cupboard','2026-12-16',NULL,'4ff39a83-b4ad-4a9b-9637-f96a913c00e5',1);
CREATE TABLE wine__tastings (
    id INTEGER PRIMARY KEY,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    review_status TEXT NOT NULL DEFAULT 'confirmed',
    source TEXT NOT NULL DEFAULT 'person',
    batch_id INTEGER,
    edited_by_person INTEGER NOT NULL DEFAULT 0,
    deleted_at TEXT,
    wine INTEGER REFERENCES wine__wines(id) ON DELETE RESTRICT,
    tasted_on TEXT,
    notes TEXT
, global_id TEXT, row_revision INTEGER NOT NULL DEFAULT 0);
INSERT INTO "wine__tastings" VALUES(1,'2026-12-24T20:08:10+00:00','2026-12-24T20:08:10+00:00','confirmed','person',NULL,0,NULL,1,'2026-12-21','Light and easy to remember.','63358de7-4ce2-45c5-bb83-ff83be942efb',1);
CREATE TABLE wine__wines (
    id INTEGER PRIMARY KEY,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    review_status TEXT NOT NULL DEFAULT 'confirmed',
    source TEXT NOT NULL DEFAULT 'person',
    batch_id INTEGER,
    edited_by_person INTEGER NOT NULL DEFAULT 0,
    deleted_at TEXT,
    name TEXT,
    producer TEXT,
    vintage INTEGER,
    region TEXT,
    grape TEXT
, global_id TEXT, row_revision INTEGER NOT NULL DEFAULT 0);
INSERT INTO "wine__wines" VALUES(1,'2026-12-24T20:08:10+00:00','2026-12-24T20:08:10+00:00','confirmed','person',NULL,0,NULL,'Weekend Rosé','Example Vineyard',2024,'Fictional Valley','Rosé blend','a78b3f8b-bda7-462d-a54c-ce38ace54c02',1);
CREATE INDEX core__audit__record__idx ON core__audit(table_name, record_id);
CREATE INDEX core__audit__at__idx ON core__audit(at);
CREATE INDEX core__proposals__status__idx ON core__proposals(status, batch_id);
CREATE INDEX core__helper_batches__helper__idx ON core__helper_batches(helper_id, created_at);
CREATE INDEX core__sync_changes__record__idx ON core__sync_changes(table_name, global_id);
CREATE INDEX core__helper_allowances__helper_day__idx ON core__helper_allowances(helper_id, day);
CREATE INDEX core__reminder_moves__target__idx ON core__reminder_moves(target_table, target_id);
CREATE INDEX people__people__birthday__idx ON people__people(birthday);
CREATE INDEX people__roles__person__idx ON people__roles(person);
CREATE INDEX people__important_info__person__idx ON people__important_info(person);
CREATE INDEX stock__items__place__idx ON stock__items(place);
CREATE INDEX stock__items__expires__idx ON stock__items(expires);
CREATE INDEX stock__movements__item__idx ON stock__movements(item);
CREATE INDEX stock__movements__happened_on__idx ON stock__movements(happened_on);
CREATE INDEX stock__places__inside__idx ON stock__places(inside);
CREATE INDEX stock__lots__item__idx ON stock__lots(item);
CREATE INDEX stock__lots__expires__idx ON stock__lots(expires);
CREATE INDEX stock__lots__place__idx ON stock__lots(place);
CREATE INDEX stock__movements__lot__idx ON stock__movements(lot);
CREATE INDEX stock__movements__expires__idx ON stock__movements(expires);
CREATE INDEX stock__movements__place__idx ON stock__movements(place);
CREATE INDEX stock__connections__place__idx ON stock__connections(place);
CREATE INDEX stock__connections__connects_to__idx ON stock__connections(connects_to);
CREATE INDEX stock__refunds__movement__idx ON stock__refunds(movement);
CREATE INDEX stock__refunds__happened_on__idx ON stock__refunds(happened_on);
CREATE INDEX vehicles__vehicles__registration_due__idx ON vehicles__vehicles(registration_due);
CREATE INDEX vehicles__vehicles__roadside_contact__idx ON vehicles__vehicles(roadside_contact);
CREATE INDEX vehicles__vehicles__parked_at__idx ON vehicles__vehicles(parked_at);
CREATE INDEX vehicles__vehicles__emergency_kit__idx ON vehicles__vehicles(emergency_kit);
CREATE INDEX vehicles__insurance__vehicle__idx ON vehicles__insurance(vehicle);
CREATE INDEX vehicles__insurance__renew_by__idx ON vehicles__insurance(renew_by);
CREATE INDEX vehicles__services__vehicle__idx ON vehicles__services(vehicle);
CREATE INDEX vehicles__services__last_done__idx ON vehicles__services(last_done);
CREATE INDEX vehicles__services__next_due__idx ON vehicles__services(next_due);
CREATE INDEX bills_insurance__commitments__provider__idx ON bills_insurance__commitments(provider);
CREATE INDEX bills_insurance__commitments__next_due__idx ON bills_insurance__commitments(next_due);
CREATE INDEX bills_insurance__commitments__vehicle__idx ON bills_insurance__commitments(vehicle);
CREATE INDEX bills_insurance__commitments__place__idx ON bills_insurance__commitments(place);
CREATE INDEX documents__documents__holder__idx ON documents__documents(holder);
CREATE INDEX documents__documents__place__idx ON documents__documents(place);
CREATE INDEX documents__documents__renew_by__idx ON documents__documents(renew_by);
CREATE INDEX garden__beds__place__idx ON garden__beds(place);
CREATE INDEX garden__plantings__bed__idx ON garden__plantings(bed);
CREATE INDEX garden__plantings__crop__idx ON garden__plantings(crop);
CREATE INDEX garden__plantings__planted_on__idx ON garden__plantings(planted_on);
CREATE INDEX garden__harvests__planting__idx ON garden__harvests(planting);
CREATE INDEX garden__harvests__harvested_on__idx ON garden__harvests(harvested_on);
CREATE INDEX garden__jobs__bed__idx ON garden__jobs(bed);
CREATE INDEX garden__jobs__due_on__idx ON garden__jobs(due_on);
CREATE INDEX garden__jobs__done_on__idx ON garden__jobs(done_on);
CREATE INDEX home_care__jobs__place__idx ON home_care__jobs(place);
CREATE INDEX home_care__jobs__who_does_it__idx ON home_care__jobs(who_does_it);
CREATE INDEX home_care__jobs__last_done__idx ON home_care__jobs(last_done);
CREATE INDEX home_care__jobs__next_due__idx ON home_care__jobs(next_due);
CREATE INDEX home_care__work_done__job__idx ON home_care__work_done(job);
CREATE INDEX home_care__work_done__done_on__idx ON home_care__work_done(done_on);
CREATE INDEX home_care__work_done__done_by__idx ON home_care__work_done(done_by);
CREATE INDEX home_layout__exits__place__idx ON home_layout__exits(place);
CREATE INDEX home_layout__shutoffs__place__idx ON home_layout__shutoffs(place);
CREATE INDEX home_layout__equipment__place__idx ON home_layout__equipment(place);
CREATE INDEX home_layout__equipment__last_tested__idx ON home_layout__equipment(last_tested);
CREATE INDEX home_layout__equipment__battery_changed__idx ON home_layout__equipment(battery_changed);
CREATE INDEX home_layout__equipment__next_check__idx ON home_layout__equipment(next_check);
CREATE INDEX home_layout__meters__place__idx ON home_layout__meters(place);
CREATE INDEX lent_out__loans__stock_item__idx ON lent_out__loans(stock_item);
CREATE INDEX lent_out__loans__borrower__idx ON lent_out__loans(borrower);
CREATE INDEX lent_out__loans__lent_on__idx ON lent_out__loans(lent_on);
CREATE INDEX lent_out__loans__due_back__idx ON lent_out__loans(due_back);
CREATE INDEX lent_out__loans__returned_on__idx ON lent_out__loans(returned_on);
CREATE INDEX medical__kits__place__idx ON medical__kits(place);
CREATE INDEX medical__kits__last_checked__idx ON medical__kits(last_checked);
CREATE INDEX medical__kits__next_check__idx ON medical__kits(next_check);
CREATE INDEX medical__kit_checks__kit__idx ON medical__kit_checks(kit);
CREATE INDEX medical__kit_checks__checked_on__idx ON medical__kit_checks(checked_on);
CREATE INDEX medical__kit_checks__next_check__idx ON medical__kit_checks(next_check);
CREATE INDEX medical__kit_checks__checked_by__idx ON medical__kit_checks(checked_by);
CREATE INDEX medical__training__person__idx ON medical__training(person);
CREATE INDEX medical__training__completed_on__idx ON medical__training(completed_on);
CREATE INDEX medical__training__renew_by__idx ON medical__training(renew_by);
CREATE INDEX medicine_doses__doses__recipient__idx ON medicine_doses__doses(recipient);
CREATE INDEX medicine_doses__doses__medication__idx ON medicine_doses__doses(medication);
CREATE INDEX medicine_doses__doses__given_at__idx ON medicine_doses__doses(given_at);
CREATE INDEX medicine_doses__doses__given_by__idx ON medicine_doses__doses(given_by);
CREATE INDEX money__accounts__starting_on__idx ON money__accounts(starting_on);
CREATE INDEX money__transactions__happened_on__idx ON money__transactions(happened_on);
CREATE INDEX money__transactions__account__idx ON money__transactions(account);
CREATE INDEX money__transfers__happened_on__idx ON money__transfers(happened_on);
CREATE INDEX money__transfers__from_account__idx ON money__transfers(from_account);
CREATE INDEX money__transfers__to_account__idx ON money__transfers(to_account);
CREATE INDEX money__bank_layouts__account__idx ON money__bank_layouts(account);
CREATE INDEX pets__pets__birthday__idx ON pets__pets(birthday);
CREATE INDEX pets__pets__owner__idx ON pets__pets(owner);
CREATE INDEX pets__pets__vet__idx ON pets__pets(vet);
CREATE INDEX pets__pets__vaccinations_due__idx ON pets__pets(vaccinations_due);
CREATE INDEX pets__treatments__pet__idx ON pets__treatments(pet);
CREATE INDEX pets__treatments__next_due__idx ON pets__treatments(next_due);
CREATE INDEX pets__given__treatment__idx ON pets__given(treatment);
CREATE INDEX pets__given__given_on__idx ON pets__given(given_on);
CREATE INDEX pets__weigh_ins__pet__idx ON pets__weigh_ins(pet);
CREATE INDEX pets__weigh_ins__day__idx ON pets__weigh_ins(day);
CREATE INDEX pets__vet_visits__pet__idx ON pets__vet_visits(pet);
CREATE INDEX pets__vet_visits__day__idx ON pets__vet_visits(day);
CREATE INDEX pets__vet_visits__vet__idx ON pets__vet_visits(vet);
CREATE INDEX pet_feeding__servings__pet__idx ON pet_feeding__servings(pet);
CREATE INDEX pet_feeding__servings__given_at__idx ON pet_feeding__servings(given_at);
CREATE INDEX pet_feeding__complete_weeks__pet__idx ON pet_feeding__complete_weeks(pet);
CREATE INDEX pet_feeding__complete_weeks__week_of__idx ON pet_feeding__complete_weeks(week_of);
CREATE INDEX readiness__answers__answered_on__idx ON readiness__answers(answered_on);
CREATE INDEX readiness__answers__review_on__idx ON readiness__answers(review_on);
CREATE INDEX readiness__drill_runs__started_on__idx ON readiness__drill_runs(started_on);
CREATE INDEX readiness__drill_runs__practised_on__idx ON readiness__drill_runs(practised_on);
CREATE INDEX readiness__drill_runs__review_on__idx ON readiness__drill_runs(review_on);
CREATE INDEX readiness__drill_steps__run__idx ON readiness__drill_steps(run);
CREATE INDEX routines__routines__place__idx ON routines__routines(place);
CREATE INDEX routines__routines__who__idx ON routines__routines(who);
CREATE INDEX routines__routines__first_due__idx ON routines__routines(first_due);
CREATE INDEX routines__routines__next_due__idx ON routines__routines(next_due);
CREATE INDEX routines__routines__last_done__idx ON routines__routines(last_done);
CREATE INDEX routines__times__routine__idx ON routines__times(routine);
CREATE INDEX routines__times__planned_for__idx ON routines__times(planned_for);
CREATE INDEX routines__times__done_on__idx ON routines__times(done_on);
CREATE INDEX routines__times__done_by__idx ON routines__times(done_by);
CREATE INDEX utilities__services__provider__idx ON utilities__services(provider);
CREATE INDEX utilities__services__fault_contact__idx ON utilities__services(fault_contact);
CREATE INDEX utilities__services__meter__idx ON utilities__services(meter);
CREATE INDEX vehicle_running__readings__vehicle__idx ON vehicle_running__readings(vehicle);
CREATE INDEX vehicle_running__readings__read_at__idx ON vehicle_running__readings(read_at);
CREATE INDEX vehicle_running__estimates__service__idx ON vehicle_running__estimates(service);
CREATE INDEX vehicle_running__estimates__provider__idx ON vehicle_running__estimates(provider);
CREATE INDEX vehicle_running__estimates__quoted_on__idx ON vehicle_running__estimates(quoted_on);
CREATE INDEX vehicle_running__estimates__good_until__idx ON vehicle_running__estimates(good_until);
CREATE INDEX wine__bottles__wine__idx ON wine__bottles(wine);
CREATE INDEX wine__bottles__bought_on__idx ON wine__bottles(bought_on);
CREATE INDEX wine__tastings__wine__idx ON wine__tastings(wine);
CREATE INDEX wine__tastings__tasted_on__idx ON wine__tastings(tasted_on);
CREATE UNIQUE INDEX people__people__global_id__idx ON people__people(global_id);
CREATE UNIQUE INDEX people__roles__global_id__idx ON people__roles(global_id);
CREATE UNIQUE INDEX people__important_info__global_id__idx ON people__important_info(global_id);
CREATE UNIQUE INDEX stock__places__global_id__idx ON stock__places(global_id);
CREATE UNIQUE INDEX stock__items__global_id__idx ON stock__items(global_id);
CREATE UNIQUE INDEX stock__lots__global_id__idx ON stock__lots(global_id);
CREATE UNIQUE INDEX stock__movements__global_id__idx ON stock__movements(global_id);
CREATE UNIQUE INDEX stock__refunds__global_id__idx ON stock__refunds(global_id);
CREATE UNIQUE INDEX stock__connections__global_id__idx ON stock__connections(global_id);
CREATE UNIQUE INDEX vehicles__vehicles__global_id__idx ON vehicles__vehicles(global_id);
CREATE UNIQUE INDEX vehicles__insurance__global_id__idx ON vehicles__insurance(global_id);
CREATE UNIQUE INDEX vehicles__services__global_id__idx ON vehicles__services(global_id);
CREATE UNIQUE INDEX bills_insurance__commitments__global_id__idx ON bills_insurance__commitments(global_id);
CREATE UNIQUE INDEX documents__documents__global_id__idx ON documents__documents(global_id);
CREATE UNIQUE INDEX documents__copy_places__global_id__idx ON documents__copy_places(global_id);
CREATE UNIQUE INDEX garden__beds__global_id__idx ON garden__beds(global_id);
CREATE UNIQUE INDEX garden__crops__global_id__idx ON garden__crops(global_id);
CREATE UNIQUE INDEX garden__plantings__global_id__idx ON garden__plantings(global_id);
CREATE UNIQUE INDEX garden__harvests__global_id__idx ON garden__harvests(global_id);
CREATE UNIQUE INDEX garden__jobs__global_id__idx ON garden__jobs(global_id);
CREATE UNIQUE INDEX home_care__jobs__global_id__idx ON home_care__jobs(global_id);
CREATE UNIQUE INDEX home_care__work_done__global_id__idx ON home_care__work_done(global_id);
CREATE UNIQUE INDEX home_layout__exits__global_id__idx ON home_layout__exits(global_id);
CREATE UNIQUE INDEX home_layout__shutoffs__global_id__idx ON home_layout__shutoffs(global_id);
CREATE UNIQUE INDEX home_layout__equipment__global_id__idx ON home_layout__equipment(global_id);
CREATE UNIQUE INDEX home_layout__meters__global_id__idx ON home_layout__meters(global_id);
CREATE UNIQUE INDEX lent_out__loans__global_id__idx ON lent_out__loans(global_id);
CREATE UNIQUE INDEX medical__kits__global_id__idx ON medical__kits(global_id);
CREATE UNIQUE INDEX medical__kit_checks__global_id__idx ON medical__kit_checks(global_id);
CREATE UNIQUE INDEX medical__training__global_id__idx ON medical__training(global_id);
CREATE UNIQUE INDEX medicine_doses__doses__global_id__idx ON medicine_doses__doses(global_id);
CREATE UNIQUE INDEX money__accounts__global_id__idx ON money__accounts(global_id);
CREATE UNIQUE INDEX money__transactions__global_id__idx ON money__transactions(global_id);
CREATE UNIQUE INDEX money__transfers__global_id__idx ON money__transfers(global_id);
CREATE UNIQUE INDEX money__categories__global_id__idx ON money__categories(global_id);
CREATE UNIQUE INDEX money__tags__global_id__idx ON money__tags(global_id);
CREATE UNIQUE INDEX money__bank_layouts__global_id__idx ON money__bank_layouts(global_id);
CREATE UNIQUE INDEX pets__pets__global_id__idx ON pets__pets(global_id);
CREATE UNIQUE INDEX pets__treatments__global_id__idx ON pets__treatments(global_id);
CREATE UNIQUE INDEX pets__given__global_id__idx ON pets__given(global_id);
CREATE UNIQUE INDEX pets__weigh_ins__global_id__idx ON pets__weigh_ins(global_id);
CREATE UNIQUE INDEX pets__vet_visits__global_id__idx ON pets__vet_visits(global_id);
CREATE UNIQUE INDEX pet_feeding__servings__global_id__idx ON pet_feeding__servings(global_id);
CREATE UNIQUE INDEX pet_feeding__complete_weeks__global_id__idx ON pet_feeding__complete_weeks(global_id);
CREATE UNIQUE INDEX readiness__answers__global_id__idx ON readiness__answers(global_id);
CREATE UNIQUE INDEX readiness__drill_runs__global_id__idx ON readiness__drill_runs(global_id);
CREATE UNIQUE INDEX readiness__drill_steps__global_id__idx ON readiness__drill_steps(global_id);
CREATE UNIQUE INDEX routines__routines__global_id__idx ON routines__routines(global_id);
CREATE UNIQUE INDEX routines__times__global_id__idx ON routines__times(global_id);
CREATE UNIQUE INDEX utilities__services__global_id__idx ON utilities__services(global_id);
CREATE UNIQUE INDEX vehicle_running__readings__global_id__idx ON vehicle_running__readings(global_id);
CREATE UNIQUE INDEX vehicle_running__estimates__global_id__idx ON vehicle_running__estimates(global_id);
CREATE UNIQUE INDEX wine__wines__global_id__idx ON wine__wines(global_id);
CREATE UNIQUE INDEX wine__bottles__global_id__idx ON wine__bottles(global_id);
CREATE UNIQUE INDEX wine__tastings__global_id__idx ON wine__tastings(global_id);
DELETE FROM "sqlite_sequence";
INSERT INTO "sqlite_sequence" VALUES('core__sync_changes',85);
COMMIT;
PRAGMA user_version = 13;
