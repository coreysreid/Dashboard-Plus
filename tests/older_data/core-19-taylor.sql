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
INSERT INTO "bills_insurance__commitments" VALUES(1,'2026-12-24T20:08:12+00:00','2026-12-24T20:08:12+00:00','confirmed','person',NULL,0,NULL,'Family car insurance','policy','vehicle',NULL,18500,'yearly','2027-01-11','Example vehicle cover description; check the policy for exclusions',1,NULL,NULL,NULL,'••••6639','c0e643ce-9be6-44fa-a79f-b3c5f787a49b',1);
CREATE TABLE collections__collections (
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
    notes TEXT
, global_id TEXT, row_revision INTEGER NOT NULL DEFAULT 0);
INSERT INTO "collections__collections" VALUES(1,'2026-12-24T20:08:12+00:00','2026-12-24T20:08:12+00:00','confirmed','person',NULL,0,NULL,'Vinyl records','vinyl',NULL,'1780bdb3-fd38-4f0a-828e-322320f459a6',0);
CREATE TABLE collections__items (
    id INTEGER PRIMARY KEY,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    review_status TEXT NOT NULL DEFAULT 'confirmed',
    source TEXT NOT NULL DEFAULT 'person',
    batch_id INTEGER,
    edited_by_person INTEGER NOT NULL DEFAULT 0,
    deleted_at TEXT,
    collection INTEGER REFERENCES collections__collections(id) ON DELETE RESTRICT,
    name TEXT,
    catalogue_number TEXT,
    condition TEXT,
    place INTEGER REFERENCES stock__places(id) ON DELETE SET NULL,
    bought_for INTEGER,
    value_now INTEGER,
    status TEXT,
    sold_for INTEGER,
    sold_on TEXT,
    notes TEXT
, global_id TEXT, row_revision INTEGER NOT NULL DEFAULT 0);
INSERT INTO "collections__items" VALUES(1,'2026-12-24T20:08:12+00:00','2026-12-24T20:08:12+00:00','confirmed','person',NULL,0,NULL,1,'Evening Signals','DEMO-LP-01','good',6,1500,2200,'owned',NULL,NULL,NULL,'95451018-1674-49f7-af0c-0e26ce4a99a6',0);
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
INSERT INTO "core__audit" VALUES(1,'2026-12-24T20:08:12+00:00','person','create','people__people',1,NULL,'{"lives_here": 1, "name": "Sam Taylor"}',NULL);
INSERT INTO "core__audit" VALUES(2,'2026-12-24T20:08:12+00:00','person','update','people__people',1,'{"birthday": null, "email": null, "notes": null, "phone": null, "relationship": null}','{"birthday": "1993-07-25", "email": "sam.taylor@example.com", "notes": "Works at Initech. In the office on Tuesdays and Thursdays, at home otherwise.", "phone": "07700 900123", "relationship": "other"}',NULL);
INSERT INTO "core__audit" VALUES(3,'2026-12-24T20:08:12+00:00','person','create','people__people',2,NULL,'{"address": "Leeds", "lives_here": 0, "name": "Chris Taylor", "notes": "Sam''s brother. Number still to add.", "relationship": "family"}',NULL);
INSERT INTO "core__audit" VALUES(4,'2026-12-24T20:08:12+00:00','person','create','people__people',3,NULL,'{"email": "priya.shah@example.com", "lives_here": 0, "name": "Priya Shah", "notes": "Lives two streets away. Has a spare key.", "phone": "07700 900456", "relationship": "friend"}',NULL);
INSERT INTO "core__audit" VALUES(5,'2026-12-24T20:08:12+00:00','person','create','people__people',4,NULL,'{"address": "Flat 4, downstairs", "lives_here": 0, "name": "Mr Okafor", "phone": "020 7946 0123", "relationship": "neighbour"}',NULL);
INSERT INTO "core__audit" VALUES(6,'2026-12-24T20:08:12+00:00','person','create','people__people',5,NULL,'{"lives_here": 0, "name": "Northgate Lettings", "notes": "Landlord''s agent. Emergency repairs line, day or night.", "phone": "0161 496 0000", "relationship": "professional"}',NULL);
INSERT INTO "core__audit" VALUES(7,'2026-12-24T20:08:12+00:00','person','create','people__people',6,NULL,'{"lives_here": 0, "name": "Initech", "notes": "Sam''s work.", "phone": "0161 496 0500", "relationship": "professional"}',NULL);
INSERT INTO "core__audit" VALUES(8,'2026-12-24T20:08:12+00:00','person','create','people__people',7,NULL,'{"lives_here": 0, "name": "Example Water UK", "phone": "07700 900790"}',NULL);
INSERT INTO "core__audit" VALUES(9,'2026-12-24T20:08:12+00:00','person','create','people__people',8,NULL,'{"lives_here": 0, "name": "Example Water Faults UK", "phone": "07700 900791"}',NULL);
INSERT INTO "core__audit" VALUES(10,'2026-12-24T20:08:12+00:00','person','create','people__roles',1,NULL,'{"person": 2, "priority": 1, "role": "emergency_contact"}',NULL);
INSERT INTO "core__audit" VALUES(11,'2026-12-24T20:08:12+00:00','person','create','people__roles',2,NULL,'{"person": 3, "priority": 2, "role": "key_holder"}',NULL);
INSERT INTO "core__audit" VALUES(12,'2026-12-24T20:08:12+00:00','person','create','people__roles',3,NULL,'{"person": 4, "priority": 3, "role": "neighbour"}',NULL);
INSERT INTO "core__audit" VALUES(13,'2026-12-24T20:08:12+00:00','person','create','people__roles',4,NULL,'{"notes": "Landlord: leaks, heating, broken locks.", "person": 5, "priority": 4, "role": "other"}',NULL);
INSERT INTO "core__audit" VALUES(14,'2026-12-24T20:08:12+00:00','person','create','people__roles',5,NULL,'{"person": 6, "priority": 5, "role": "workplace"}',NULL);
INSERT INTO "core__audit" VALUES(15,'2026-12-24T20:08:12+00:00','person','create','people__important_info',1,NULL,'{"detail": "Coeliac disease: strictly gluten free.", "kind": "dietary", "person": 1}',NULL);
INSERT INTO "core__audit" VALUES(16,'2026-12-24T20:08:12+00:00','person','create','stock__places',1,NULL,'{"name": "Kitchen"}',NULL);
INSERT INTO "core__audit" VALUES(17,'2026-12-24T20:08:12+00:00','person','create','stock__places',2,NULL,'{"name": "Hall"}',NULL);
INSERT INTO "core__audit" VALUES(18,'2026-12-24T20:08:12+00:00','person','create','stock__places',3,NULL,'{"name": "Outside"}',NULL);
INSERT INTO "core__audit" VALUES(19,'2026-12-24T20:08:12+00:00','person','create','stock__places',4,NULL,'{"inside": 1, "name": "Kitchen cupboard"}',NULL);
INSERT INTO "core__audit" VALUES(20,'2026-12-24T20:08:12+00:00','person','create','stock__places',5,NULL,'{"inside": 1, "name": "Under the sink"}',NULL);
INSERT INTO "core__audit" VALUES(21,'2026-12-24T20:08:12+00:00','person','create','stock__places',6,NULL,'{"inside": 2, "name": "Hall cupboard", "notes": "Next to the boiler."}',NULL);
INSERT INTO "core__audit" VALUES(22,'2026-12-24T20:08:12+00:00','person','create','stock__places',7,NULL,'{"inside": 3, "name": "Bike shed"}',NULL);
INSERT INTO "core__audit" VALUES(23,'2026-12-24T20:08:12+00:00','person','create','stock__places',8,NULL,'{"inside": 1, "name": "Windowsill"}',NULL);
INSERT INTO "core__audit" VALUES(24,'2026-12-24T20:08:12+00:00','person','create','stock__connections',1,NULL,'{"connects_to": 1, "kind": "door", "place": 2}',NULL);
INSERT INTO "core__audit" VALUES(25,'2026-12-24T20:08:12+00:00','person','create','stock__connections',2,NULL,'{"connects_to": 3, "kind": "outside_door", "notes": "Front door.", "place": 2}',NULL);
INSERT INTO "core__audit" VALUES(26,'2026-12-24T20:08:12+00:00','person','create','stock__items',1,NULL,'{"category": "water", "drinking": 1, "minimum": 9.0, "name": "Bottled water (6 x 2 L)", "unit": "litres"}',NULL);
INSERT INTO "core__audit" VALUES(27,'2026-12-24T20:08:12+00:00','person','create','stock__lots',1,NULL,'{"expires": "2027-08-21", "item": 1, "place": 6, "quantity": 0.0, "unit": "litres"}',NULL);
INSERT INTO "core__audit" VALUES(28,'2026-12-24T20:08:12+00:00','person','update','stock__items',1,'{"quantity": null}','{"quantity": 0.0}',NULL);
INSERT INTO "core__audit" VALUES(29,'2026-12-24T20:08:12+00:00','person','create','stock__items',2,NULL,'{"category": "water", "drinking": 0, "name": "Distilled water (for the iron)", "notes": "For the steam iron. Not for drinking.", "unit": "litres"}',NULL);
INSERT INTO "core__audit" VALUES(30,'2026-12-24T20:08:12+00:00','person','create','stock__lots',2,NULL,'{"item": 2, "place": 5, "quantity": 1.0, "unit": "litres"}',NULL);
INSERT INTO "core__audit" VALUES(31,'2026-12-24T20:08:12+00:00','person','update','stock__items',2,'{"quantity": null}','{"quantity": 1.0}',NULL);
INSERT INTO "core__audit" VALUES(32,'2026-12-24T20:08:12+00:00','person','create','stock__items',3,NULL,'{"category": "pantry", "minimum": 2.0, "name": "Gluten-free pasta", "unit": "packs"}',NULL);
INSERT INTO "core__audit" VALUES(33,'2026-12-24T20:08:12+00:00','person','create','stock__lots',3,NULL,'{"expires": "2027-06-22", "item": 3, "place": 4, "quantity": 2.0, "unit": "packs"}',NULL);
INSERT INTO "core__audit" VALUES(34,'2026-12-24T20:08:12+00:00','person','update','stock__items',3,'{"expires": null, "quantity": null}','{"expires": "2027-06-22", "quantity": 2.0}',NULL);
INSERT INTO "core__audit" VALUES(35,'2026-12-24T20:08:12+00:00','person','create','stock__items',4,NULL,'{"category": "pantry", "minimum": 4.0, "name": "Tinned soup", "unit": "tins"}',NULL);
INSERT INTO "core__audit" VALUES(36,'2026-12-24T20:08:12+00:00','person','create','stock__lots',4,NULL,'{"expires": "2027-11-09", "item": 4, "place": 4, "quantity": 4.0, "unit": "tins"}',NULL);
INSERT INTO "core__audit" VALUES(37,'2026-12-24T20:08:12+00:00','person','update','stock__items',4,'{"expires": null, "quantity": null}','{"expires": "2027-11-09", "quantity": 4.0}',NULL);
INSERT INTO "core__audit" VALUES(38,'2026-12-24T20:08:12+00:00','person','create','stock__items',5,NULL,'{"category": "pantry", "minimum": 1.0, "name": "Oat milk", "unit": "cartons"}',NULL);
INSERT INTO "core__audit" VALUES(39,'2026-12-24T20:08:12+00:00','person','create','stock__lots',5,NULL,'{"expires": "2026-12-30", "item": 5, "place": 4, "quantity": 0.0, "unit": "cartons"}',NULL);
INSERT INTO "core__audit" VALUES(40,'2026-12-24T20:08:12+00:00','person','update','stock__items',5,'{"quantity": null}','{"quantity": 0.0}',NULL);
INSERT INTO "core__audit" VALUES(41,'2026-12-24T20:08:12+00:00','person','create','stock__items',6,NULL,'{"category": "first_aid", "minimum": 1.0, "name": "Paracetamol", "unit": "packs"}',NULL);
INSERT INTO "core__audit" VALUES(42,'2026-12-24T20:08:12+00:00','person','create','stock__lots',6,NULL,'{"expires": "2027-05-23", "item": 6, "place": 4, "quantity": 1.0, "unit": "packs"}',NULL);
INSERT INTO "core__audit" VALUES(43,'2026-12-24T20:08:12+00:00','person','update','stock__items',6,'{"expires": null, "quantity": null}','{"expires": "2027-05-23", "quantity": 1.0}',NULL);
INSERT INTO "core__audit" VALUES(44,'2026-12-24T20:08:12+00:00','person','create','stock__items',7,NULL,'{"category": "first_aid", "name": "Plasters", "unit": "plasters"}',NULL);
INSERT INTO "core__audit" VALUES(45,'2026-12-24T20:08:12+00:00','person','create','stock__lots',7,NULL,'{"item": 7, "place": 4, "quantity": 20.0, "unit": "plasters"}',NULL);
INSERT INTO "core__audit" VALUES(46,'2026-12-24T20:08:12+00:00','person','update','stock__items',7,'{"quantity": null}','{"quantity": 20.0}',NULL);
INSERT INTO "core__audit" VALUES(47,'2026-12-24T20:08:12+00:00','person','create','stock__items',8,NULL,'{"category": "power", "minimum": 1.0, "name": "Torch", "unit": "torches"}',NULL);
INSERT INTO "core__audit" VALUES(48,'2026-12-24T20:08:12+00:00','person','create','stock__lots',8,NULL,'{"item": 8, "place": 6, "quantity": 1.0, "unit": "torches"}',NULL);
INSERT INTO "core__audit" VALUES(49,'2026-12-24T20:08:12+00:00','person','update','stock__items',8,'{"quantity": null}','{"quantity": 1.0}',NULL);
INSERT INTO "core__audit" VALUES(50,'2026-12-24T20:08:12+00:00','person','create','stock__items',9,NULL,'{"category": "power", "minimum": 4.0, "name": "AA batteries", "unit": "batteries"}',NULL);
INSERT INTO "core__audit" VALUES(51,'2026-12-24T20:08:12+00:00','person','create','stock__lots',9,NULL,'{"item": 9, "place": 6, "quantity": 2.0, "unit": "batteries"}',NULL);
INSERT INTO "core__audit" VALUES(52,'2026-12-24T20:08:12+00:00','person','update','stock__items',9,'{"quantity": null}','{"quantity": 2.0}',NULL);
INSERT INTO "core__audit" VALUES(53,'2026-12-24T20:08:12+00:00','person','create','stock__items',10,NULL,'{"category": "cleaning", "minimum": 1.0, "name": "Washing-up liquid", "unit": "bottles"}',NULL);
INSERT INTO "core__audit" VALUES(54,'2026-12-24T20:08:12+00:00','person','create','stock__lots',10,NULL,'{"item": 10, "place": 5, "quantity": 1.0, "unit": "bottles"}',NULL);
INSERT INTO "core__audit" VALUES(55,'2026-12-24T20:08:12+00:00','person','update','stock__items',10,'{"quantity": null}','{"quantity": 1.0}',NULL);
INSERT INTO "core__audit" VALUES(56,'2026-12-24T20:08:12+00:00','person','create','stock__items',11,NULL,'{"category": "other", "minimum": 1.0, "name": "Bike inner tube", "unit": "tubes"}',NULL);
INSERT INTO "core__audit" VALUES(57,'2026-12-24T20:08:12+00:00','person','create','stock__lots',11,NULL,'{"item": 11, "place": 7, "quantity": 1.0, "unit": "tubes"}',NULL);
INSERT INTO "core__audit" VALUES(58,'2026-12-24T20:08:12+00:00','person','update','stock__items',11,'{"quantity": null}','{"quantity": 1.0}',NULL);
INSERT INTO "core__audit" VALUES(59,'2026-12-24T20:08:12+00:00','person','create','stock__items',12,NULL,'{"category": "hardware", "name": "Picture hooks", "unit": "packs"}',NULL);
INSERT INTO "core__audit" VALUES(60,'2026-12-24T20:08:12+00:00','person','create','stock__lots',12,NULL,'{"item": 12, "place": 6, "quantity": 1.0, "unit": "packs"}',NULL);
INSERT INTO "core__audit" VALUES(61,'2026-12-24T20:08:12+00:00','person','update','stock__items',12,'{"quantity": null}','{"quantity": 1.0}',NULL);
INSERT INTO "core__audit" VALUES(62,'2026-12-24T20:08:12+00:00','person','create','stock__movements',1,NULL,'{"amount": 12.0, "currency": null, "happened_on": "2026-12-16", "item": 1, "lot": 1, "notes": "After the storm warning on the news.", "paid_total": null, "price_basis": null, "reason": "bought", "unit": "litres"}',NULL);
INSERT INTO "core__audit" VALUES(63,'2026-12-24T20:08:12+00:00','person','update','stock__lots',1,'{"quantity": 0}','{"quantity": 12.0}',NULL);
INSERT INTO "core__audit" VALUES(64,'2026-12-24T20:08:12+00:00','person','update','stock__items',1,'{"expires": null, "quantity": 0.0}','{"expires": "2027-08-21", "quantity": 12.0}',NULL);
INSERT INTO "core__audit" VALUES(65,'2026-12-24T20:08:12+00:00','person','create','stock__movements',2,NULL,'{"amount": 1.0, "currency": null, "happened_on": "2026-12-21", "item": 4, "lot": 4, "paid_total": null, "price_basis": null, "reason": "used", "unit": "tins"}',NULL);
INSERT INTO "core__audit" VALUES(66,'2026-12-24T20:08:12+00:00','person','update','stock__lots',4,'{"quantity": 4.0}','{"quantity": 3.0}',NULL);
INSERT INTO "core__audit" VALUES(67,'2026-12-24T20:08:12+00:00','person','update','stock__items',4,'{"quantity": 4.0}','{"quantity": 3.0}',NULL);
INSERT INTO "core__audit" VALUES(68,'2026-12-24T20:08:12+00:00','person','create','stock__movements',3,NULL,'{"amount": 2.0, "currency": "GBP", "happened_on": "2026-12-23", "item": 5, "lot": 5, "paid_total": 330, "price": 165, "price_basis": "each", "reason": "bought", "unit": "cartons"}',NULL);
INSERT INTO "core__audit" VALUES(69,'2026-12-24T20:08:12+00:00','person','update','stock__lots',5,'{"quantity": 0}','{"quantity": 2.0}',NULL);
INSERT INTO "core__audit" VALUES(70,'2026-12-24T20:08:12+00:00','person','update','stock__items',5,'{"expires": null, "quantity": 0.0}','{"expires": "2026-12-30", "quantity": 2.0}',NULL);
INSERT INTO "core__audit" VALUES(71,'2026-12-24T20:08:12+00:00','person','create','medical__kits',1,NULL,'{"kept": "home", "last_checked": "2026-12-04", "name": "Small first aid kit", "place": 4}',NULL);
INSERT INTO "core__audit" VALUES(72,'2026-12-24T20:08:12+00:00','person','create','medical__kit_checks',1,NULL,'{"checked_by": 1, "checked_on": "2026-12-04", "kit": 1, "notes": "Checked supplies; next check date not chosen yet."}',NULL);
INSERT INTO "core__audit" VALUES(73,'2026-12-24T20:08:12+00:00','person','create','home_layout__exits',1,NULL,'{"floor": "Second floor", "name": "Flat door", "place": 2, "route": "Out of the flat door and down the shared stairs to the street door."}',NULL);
INSERT INTO "core__audit" VALUES(74,'2026-12-24T20:08:12+00:00','person','create','home_layout__meters',1,NULL,'{"how_to_find": "Inside the kitchen cupboard.", "kind": "water", "name": "Flat water meter", "place": 4}',NULL);
INSERT INTO "core__audit" VALUES(75,'2026-12-24T20:08:12+00:00','person','create','vehicles__vehicles',1,NULL,'{"name": "Small car", "notes": "Parked on the street outside the flats.", "registration_due": "2027-04-13"}',NULL);
INSERT INTO "core__audit" VALUES(76,'2026-12-24T20:08:12+00:00','person','create','vehicles__services',1,NULL,'{"last_done": "2026-01-13", "name": "MOT test", "next_due": "2027-01-13", "vehicle": 1}',NULL);
INSERT INTO "core__audit" VALUES(77,'2026-12-24T20:08:12+00:00','person','create','vehicle_running__readings',1,NULL,'{"distance": 70200, "read_at": "2026-12-23T17:00:00", "unit": "mi", "vehicle": 1}',NULL);
INSERT INTO "core__audit" VALUES(78,'2026-12-24T20:08:12+00:00','person','create','vehicle_running__estimates',1,NULL,'{"amount": 5500, "kind": "other", "quoted_on": "2026-12-20", "service": 1}',NULL);
INSERT INTO "core__audit" VALUES(79,'2026-12-24T20:08:12+00:00','person','create','documents__documents',1,NULL,'{"holder": 1, "kind": "property", "name": "Tenancy agreement", "place": 6}',NULL);
INSERT INTO "core__audit" VALUES(80,'2026-12-24T20:08:12+00:00','person','create','documents__documents',2,NULL,'{"holder": 1, "kind": "warranty", "name": "Bicycle warranty", "renew_by": "2027-04-23"}',NULL);
INSERT INTO "core__audit" VALUES(81,'2026-12-24T20:08:12+00:00','person','create','home_care__jobs',1,NULL,'{"kind": "heating_cooling", "name": "Boiler service", "next_due": "2027-02-02", "notes": "The letting agent books the engineer and sends the date.", "place": 6, "who_does_it": 5}',NULL);
INSERT INTO "core__audit" VALUES(82,'2026-12-24T20:08:12+00:00','person','create','home_care__jobs',2,NULL,'{"kind": "heating_cooling", "name": "Bleed the radiators", "who_does_it": 1}',NULL);
INSERT INTO "core__audit" VALUES(83,'2026-12-24T20:08:12+00:00','person','create','lent_out__loans',1,NULL,'{"borrower": 2, "due_back": "2026-12-22", "lent_on": "2026-12-04", "name": "Spare bike pump", "status": "out"}',NULL);
INSERT INTO "core__audit" VALUES(84,'2026-12-24T20:08:12+00:00','person','create','garden__beds',1,NULL,'{"name": "Kitchen windowsill pot", "place": 8}',NULL);
INSERT INTO "core__audit" VALUES(85,'2026-12-24T20:08:12+00:00','person','create','garden__crops',1,NULL,'{"name": "Parsley", "variety": "Example leaf"}',NULL);
INSERT INTO "core__audit" VALUES(86,'2026-12-24T20:08:12+00:00','person','create','garden__plantings',1,NULL,'{"bed": 1, "crop": 1, "name": "Windowsill parsley 2026", "planted_on": "2026-11-19", "quantity": 1}',NULL);
INSERT INTO "core__audit" VALUES(87,'2026-12-24T20:08:12+00:00','person','create','garden__harvests',1,NULL,'{"amount": 1.0, "harvested_on": "2026-12-22", "planting": 1, "unit": "bunches"}',NULL);
INSERT INTO "core__audit" VALUES(88,'2026-12-24T20:08:12+00:00','person','create','garden__jobs',1,NULL,'{"bed": 1, "done": 0, "due_on": "2026-12-30", "title": "Check windowsill pot"}',NULL);
INSERT INTO "core__audit" VALUES(89,'2026-12-24T20:08:12+00:00','person','create','wine__wines',1,NULL,'{"grape": "Ros\u00e9 blend", "name": "Weekend Ros\u00e9", "producer": "Example Vineyard", "region": "Fictional Valley", "vintage": 2024}',NULL);
INSERT INTO "core__audit" VALUES(90,'2026-12-24T20:08:12+00:00','person','create','wine__bottles',1,NULL,'{"bought_on": "2026-12-16", "place": "Kitchen cupboard", "quantity": 1, "wine": 1}',NULL);
INSERT INTO "core__audit" VALUES(91,'2026-12-24T20:08:12+00:00','person','create','wine__tastings',1,NULL,'{"notes": "Light and easy to remember.", "tasted_on": "2026-12-21", "wine": 1}',NULL);
INSERT INTO "core__audit" VALUES(92,'2026-12-24T20:08:12+00:00','person','create','collections__collections',1,NULL,'{"kind": "vinyl", "name": "Vinyl records"}',NULL);
INSERT INTO "core__audit" VALUES(93,'2026-12-24T20:08:12+00:00','person','create','collections__items',1,NULL,'{"bought_for": 1500, "catalogue_number": "DEMO-LP-01", "collection": 1, "condition": "good", "name": "Evening Signals", "place": 6, "status": "owned", "value_now": 2200}',NULL);
INSERT INTO "core__audit" VALUES(94,'2026-12-24T20:08:12+00:00','person','create','utilities__services',1,NULL,'{"account_last4": "\u2022\u2022\u2022\u20220103", "fault_contact": 8, "kind": "water", "meter": 1, "name": "Flat water", "provider": 7}',NULL);
INSERT INTO "core__audit" VALUES(95,'2026-12-24T20:08:12+00:00','person','create','bills_insurance__commitments',1,NULL,'{"amount": 18500, "category": "vehicle", "covers": "Example vehicle cover description; check the policy for exclusions", "frequency": "yearly", "kind": "policy", "name": "Family car insurance", "next_due": "2027-01-11", "reference_last4": "\u2022\u2022\u2022\u20226639", "vehicle": 1}',NULL);
INSERT INTO "core__audit" VALUES(96,'2026-12-24T20:08:12+00:00','person','create','readiness__answers',1,NULL,'{"answer": "not_yet", "answered_on": "2026-12-24", "note": "Choose a local warning source.", "prompt": "storm-storm-alerts", "review_on": "2027-01-23"}',NULL);
INSERT INTO "core__audit" VALUES(97,'2026-12-24T20:08:12+00:00','person','create','readiness__answers',2,NULL,'{"answer": "not_yet", "answered_on": "2026-12-20", "note": "Chris is the contact, but his phone number still needs adding.", "prompt": "leaving-contact-away", "review_on": "2027-01-19"}',NULL);
INSERT INTO "core__audit" VALUES(98,'2026-12-24T20:08:12+00:00','person','create','readiness__drill_runs',1,NULL,'{"practised_on": "2026-12-23", "review_on": "2027-12-23", "scenario": "bedroom-fire-night", "scenario_version": 1, "started_on": "2026-12-23", "status": "practised"}',NULL);
INSERT INTO "core__audit" VALUES(99,'2026-12-24T20:08:12+00:00','person','create','routines__routines',1,NULL,'{"first_due": "2026-12-25", "name": "Water the windowsill herbs", "next_due": "2026-12-25", "paused": 0, "place": 8, "repeat_count": 3, "repeat_unit": "days"}',NULL);
INSERT INTO "core__audit" VALUES(100,'2026-12-24T20:08:12+00:00','person','create','routines__routines',2,NULL,'{"name": "Defrost the freezer", "paused": 0, "place": 1}',NULL);
CREATE TABLE core__complete_through (
    id INTEGER PRIMARY KEY,
    measure TEXT NOT NULL CHECK (length(measure) BETWEEN 3 AND 120),
    since TEXT NOT NULL,
    through TEXT NOT NULL,
    said_at TEXT NOT NULL,
    said_by TEXT NOT NULL DEFAULT 'person' CHECK (said_by = 'person'),
    taken_back_at TEXT,
    CHECK (since <= through)
);
CREATE TABLE core__cover_kept (
    id INTEGER PRIMARY KEY,
    day TEXT NOT NULL CHECK (length(day) = 10),
    supply TEXT NOT NULL CHECK (length(supply) BETWEEN 3 AND 120),
    days REAL NOT NULL CHECK (days >= 0),
    target_days REAL NOT NULL,
    people INTEGER,
    pets INTEGER,
    kept_at TEXT NOT NULL,
    UNIQUE (supply, day)
);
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
CREATE TABLE core__low_kept (
    id INTEGER PRIMARY KEY,
    day TEXT NOT NULL UNIQUE CHECK (length(day) = 10),
    low INTEGER NOT NULL CHECK (low >= 0),
    none_left INTEGER NOT NULL CHECK (none_left >= 0 AND none_left <= low),
    items TEXT NOT NULL,
    kept_at TEXT NOT NULL
);
CREATE TABLE core__migrations (
    track TEXT NOT NULL,
    number INTEGER NOT NULL,
    name TEXT NOT NULL,
    checksum TEXT NOT NULL,
    applied_at TEXT NOT NULL,
    PRIMARY KEY (track, number)
);
INSERT INTO "core__migrations" VALUES('core',1,'core_tables','90a6691d253f366c93e37ce1b75f13dba6d49584fac67ac42f7226d5a5f4bbe1','2026-12-24T20:08:11+00:00');
INSERT INTO "core__migrations" VALUES('core',2,'audit_history','6c6e5ed62bcfeeec1e75bdb39c15cef5316c2383a5a1aec82592076c3858a173','2026-12-24T20:08:11+00:00');
INSERT INTO "core__migrations" VALUES('core',3,'helpers','40ed1ab7689e2ca1a21918553045ea5bd62688afbae551764bff98e2890c1fc8','2026-12-24T20:08:11+00:00');
INSERT INTO "core__migrations" VALUES('core',4,'import_batches','7dcd2d51cf388a4c083a6312e22f41cdf4aad75fd9951b5fc3002ae757097fcc','2026-12-24T20:08:11+00:00');
INSERT INTO "core__migrations" VALUES('core',5,'helper_key_rotation','a89e024aa663e01707b3e7d9db0e2639bf7861ccdb88344ec51fc1f9462eb98e','2026-12-24T20:08:11+00:00');
INSERT INTO "core__migrations" VALUES('core',6,'proposal_source_lines','f1fae15d7dc63032028c3867d8620600f254fcc0eca5a137414eadfe160ebf03','2026-12-24T20:08:11+00:00');
INSERT INTO "core__migrations" VALUES('core',7,'sync_identity','33fed08686d953047eb52d618acb0b5866175a2aea9d7e8fedcfdbd0321243f0','2026-12-24T20:08:11+00:00');
INSERT INTO "core__migrations" VALUES('core',8,'helper_daily_allowance','c42ed8bf0348accd1178caa2ee66136c324281cd2de64909e50270f54f2491bc','2026-12-24T20:08:11+00:00');
INSERT INTO "core__migrations" VALUES('core',9,'receipt_lines_and_repeats','9f29bcf5793fc8051d55d80d73b38505bde573113b00c3cb7580f78dfca6779a','2026-12-24T20:08:11+00:00');
INSERT INTO "core__migrations" VALUES('core',10,'reminder_moves','62a37e205ce06b46c32dae5fce8dc71238570f27abbc3cd7bb88c5c1f7ed4ab6','2026-12-24T20:08:11+00:00');
INSERT INTO "core__migrations" VALUES('core',11,'sharing_choices','fbb9611e9718141ee7221f6ceb7f7102f4eced41726f2d4be7eb7ecb89b69495','2026-12-24T20:08:11+00:00');
INSERT INTO "core__migrations" VALUES('core',12,'page_layouts','213dd805cb546d5622c04367f3e3e6c55e0a0732436a38620b7a3eab5cc94493','2026-12-24T20:08:11+00:00');
INSERT INTO "core__migrations" VALUES('core',13,'my_views','03b2513ef2b5bb88e8e28e1932d51d1dbc13b132eab7f1e19a91c878d59b6d85','2026-12-24T20:08:11+00:00');
INSERT INTO "core__migrations" VALUES('core',14,'change_suggestions','f1b848aedcfcdeb611a3e0194a9bf0d99a727412092656fe0e09ba0bf9ff8295','2026-12-24T20:08:11+00:00');
INSERT INTO "core__migrations" VALUES('core',15,'shopping_list','d0d6fe4bdebbcd4f2608b10a551118f5f3d90903150de5cad536ca3ec7fe4154','2026-12-24T20:08:11+00:00');
INSERT INTO "core__migrations" VALUES('core',16,'complete_through','ac33bb7125b04619cbdca183281e336326afb33400352be98f9ae4a4dd4e2b19','2026-12-24T20:08:11+00:00');
INSERT INTO "core__migrations" VALUES('core',17,'seasonal_ticks','781c8e0d2910c313335ddfb12a1a0ea2381850cded266b047baa32befd8d2d51','2026-12-24T20:08:11+00:00');
INSERT INTO "core__migrations" VALUES('core',18,'cover_kept','023714ebaa62204c00e76b76a0c5d0c79df2c503f4b423f8a1dd50df87d92aca','2026-12-24T20:08:11+00:00');
INSERT INTO "core__migrations" VALUES('core',19,'low_kept','39988300f154037d6e066540a7f636ff8dc441a9a62955c9c14ef0fb08bbdfc7','2026-12-24T20:08:11+00:00');
INSERT INTO "core__migrations" VALUES('people',1,'first_tables','8a1068c9acc757d8eb54ef7683f899752093e3103503b25f5f99cda5fe28a052','2026-12-24T20:08:11+00:00');
INSERT INTO "core__migrations" VALUES('stock',1,'first_tables','14f0e017a4fa8391a1e206a667ab1f25b5a1d1ba044dc9e09baf05beda8c879c','2026-12-24T20:08:11+00:00');
INSERT INTO "core__migrations" VALUES('stock',2,'stock_in_and_out','44151527841e9680fa4d14e0c550dfd9c2365d8d9b0e195a9dd26e27081bd44d','2026-12-24T20:08:11+00:00');
INSERT INTO "core__migrations" VALUES('stock',3,'drinking_water','54a31d8fe1b0533ec5e9119176c753fb2e1f759bf5e858e290fca091059f8b4d','2026-12-24T20:08:11+00:00');
INSERT INTO "core__migrations" VALUES('stock',4,'places_inside_places','dc69648a82c766e7a1d39fc4ddf3578836e4bf4eb4948a36e01ebe7242224658','2026-12-24T20:08:11+00:00');
INSERT INTO "core__migrations" VALUES('stock',5,'batches','74d5f779363b2e03105b58bd78e6c582e37fa5603d414c9124e5c1b15cbf0396','2026-12-24T20:08:11+00:00');
INSERT INTO "core__migrations" VALUES('stock',6,'connections_between_places','fc114b65c122c877219ef016a336a00b782d668a11e857f9a493ae263de649a4','2026-12-24T20:08:11+00:00');
INSERT INTO "core__migrations" VALUES('stock',7,'way_out_sketch_facts','379958f3ee2e466f9d7960acb7aaf7709b138d22bac87ebbfa2d106d4c16c290','2026-12-24T20:08:11+00:00');
INSERT INTO "core__migrations" VALUES('stock',8,'purchase_prices','4f515991cac39158b0d47ec4c6adf533d890ab754cf90befacbe9ae5bc56009e','2026-12-24T20:08:11+00:00');
INSERT INTO "core__migrations" VALUES('stock',9,'money_back','e8f9af135ec8bb46d19a4c1a6f1fe037468427ba00b1ab034d7bca885c764dc9','2026-12-24T20:08:11+00:00');
INSERT INTO "core__migrations" VALUES('stock',10,'unit_kept_with_amounts','f5e34cf3746a5c4ecf8fd329d061abca01dd88c1b64b51a016bc9d57ff4cddd1','2026-12-24T20:08:11+00:00');
INSERT INTO "core__migrations" VALUES('vehicles',1,'first_tables','1fbb274be067463ce3c1829dc71cabff26812a10d3f8ffdbd6fe18e659293542','2026-12-24T20:08:11+00:00');
INSERT INTO "core__migrations" VALUES('bills_insurance',1,'initial','d5edb81bd543b8ad0c5bbf85fe789ec466bb25e0e9c34e8c2da76b1f4f4b24cd','2026-12-24T20:08:11+00:00');
INSERT INTO "core__migrations" VALUES('bills_insurance',2,'last_four_digits','cbca79bb254ffac2899dc42b427c36ec25d01ce37657f9212a07e93eaa8e28ba','2026-12-24T20:08:11+00:00');
INSERT INTO "core__migrations" VALUES('collections',1,'first_tables','e85017f401aa70c1f88112e6b5d37e97fefea790d327b77c4e6a0c878f0c238a','2026-12-24T20:08:11+00:00');
INSERT INTO "core__migrations" VALUES('documents',1,'first_tables','5a1474ba8ac58d100f057dfe726acc022cdf3bad86fcb66cc3d9f72fb6b33a03','2026-12-24T20:08:11+00:00');
INSERT INTO "core__migrations" VALUES('documents',2,'copies_also_kept','363eed3a028579c4c9d6c0be3ff503820f7ae476ee7ef736bb86fca995721f25','2026-12-24T20:08:11+00:00');
INSERT INTO "core__migrations" VALUES('garden',1,'first_tables','e113474cab6a73ef5468b6cd273c90d40c54f9024bd088ae82f445e0b755e3d9','2026-12-24T20:08:11+00:00');
INSERT INTO "core__migrations" VALUES('garden',2,'done_on','21683f883d6442a8ef171081054645c61f0de802ffac650bd5febd03c381137b','2026-12-24T20:08:11+00:00');
INSERT INTO "core__migrations" VALUES('grab_list',1,'first_tables','b751461b0dd9d0b22cee7dd382a898da78b96c5de296209d75790471c0ad2b95','2026-12-24T20:08:11+00:00');
INSERT INTO "core__migrations" VALUES('home_care',1,'first_tables','2402ccd888b4731856affe6f78820a69b49117c78e7f7a8cc28b1d3f526f9c08','2026-12-24T20:08:11+00:00');
INSERT INTO "core__migrations" VALUES('home_care',2,'repeat_choice','06d7e0783b0147d6c8fadacfc6c59e50c9f5fa0a5d61f924a847b43d9ef2653a','2026-12-24T20:08:11+00:00');
INSERT INTO "core__migrations" VALUES('home_inventory',1,'initial','c7b925ab49d2d074c8c687b65639ebb8b05951e4df0ca911c985ed8456cd5b42','2026-12-24T20:08:11+00:00');
INSERT INTO "core__migrations" VALUES('home_layout',1,'first_tables','63f91a407ad2cd0392705cf5299849869b9b4258999b9133b1de5024822d0f58','2026-12-24T20:08:11+00:00');
INSERT INTO "core__migrations" VALUES('home_layout',2,'private_access_details','62884d547edc152839ffc812e0612b3366904db873c98803e4d20429673134c2','2026-12-24T20:08:11+00:00');
INSERT INTO "core__migrations" VALUES('home_layout',3,'who_to_ask_instead_of_codes','8904f3bf37662ad581c01eb4147a8ab7eab26e4eb2d35f62278dff141ef38a2a','2026-12-24T20:08:11+00:00');
INSERT INTO "core__migrations" VALUES('lent_out',1,'first_tables','198c2b9507175df7dfa314b587201fda77e857b6d4767a2f0ea2c7c2322cddb0','2026-12-24T20:08:11+00:00');
INSERT INTO "core__migrations" VALUES('medical',1,'first_tables','a506430e78ad19b54883852a5dc1e3089ceb56371e5a1011b055e53025daffb1','2026-12-24T20:08:11+00:00');
INSERT INTO "core__migrations" VALUES('medical',2,'where_kits_are_kept','b3a80d483126f678394b2dc34d4f182f2b63ea0e854b846316e095452ecd2f1a','2026-12-24T20:08:11+00:00');
INSERT INTO "core__migrations" VALUES('medicine_doses',1,'initial','faf387dc367c4bf5ec1ab24182b06360efd982dcfab3c6def6a5abe58b0785cf','2026-12-24T20:08:11+00:00');
INSERT INTO "core__migrations" VALUES('medicine_plan',1,'initial','e14667cfd7b6d117218272298df31102c3284053b991a7d2d4166d430a159ab4','2026-12-24T20:08:11+00:00');
INSERT INTO "core__migrations" VALUES('money',1,'initial','5993174e6a945012757f71999ea6aefd5c230093ef9c381716cd615acd3eb2ad','2026-12-24T20:08:11+00:00');
INSERT INTO "core__migrations" VALUES('money',2,'bank_file_layouts','09fe5e07ed77612feb7c94259240eb62a7ced3ca6ac83922d747776fdf52625e','2026-12-24T20:08:11+00:00');
INSERT INTO "core__migrations" VALUES('money',3,'monthly_plans','c0b16bbd5fc1ab3a09d99768afb9088e40925a9c2eb261a026323d56b001d1b5','2026-12-24T20:08:11+00:00');
INSERT INTO "core__migrations" VALUES('money',4,'money_back_links','9777b35ad95def55a81ee03c934cfa771ec5a8bab505278d12a555f27a752a43','2026-12-24T20:08:11+00:00');
INSERT INTO "core__migrations" VALUES('money',5,'vehicle_link','3456fb875ec49e1cad88b21d95a89f77e099a56555528d6fe8e9440b1264e10e','2026-12-24T20:08:11+00:00');
INSERT INTO "core__migrations" VALUES('person_visits',1,'first_tables','3879b8dd9991cf62ef0c3b38b6170c5fc42fde95181b5f73fed47ece4c6e7175','2026-12-24T20:08:11+00:00');
INSERT INTO "core__migrations" VALUES('pets',1,'first_tables','e93cc29bf8602b4d8c6622105d7a9ea93c3035def2dcf538d1ca2b56d18e4bd0','2026-12-24T20:08:11+00:00');
INSERT INTO "core__migrations" VALUES('pets',2,'weight_unit_kept','9e323f0245190eee35e55497587eac3b6eb7bd0f3d93d49f39847ed683a6fbf3','2026-12-24T20:08:11+00:00');
INSERT INTO "core__migrations" VALUES('pets',3,'tell_me_if_the_weight_crosses','734a69a756b3db9e7e457eef607a3f4be160c6055b77e38044a38896b37e03f3','2026-12-24T20:08:11+00:00');
INSERT INTO "core__migrations" VALUES('pets',4,'notes_on_charts','443ac7ba44321bb6261482ecb9295f0ae2cb173eb09af06768be5937c7ca9eff','2026-12-24T20:08:11+00:00');
INSERT INTO "core__migrations" VALUES('pets',5,'leave_days_out','292db747b531c32e388da8f9ed5451258ca8d670aeb413a35fc505caa1056f75','2026-12-24T20:08:11+00:00');
INSERT INTO "core__migrations" VALUES('pet_feeding',1,'initial','751d61e43f4169a0f75ab15f6307b0073eb51b3b2dd4b63482151ed013bc9c8c','2026-12-24T20:08:11+00:00');
INSERT INTO "core__migrations" VALUES('pet_feeding',2,'weeks_checked_complete','0345c864ae7250e2190c6eeecf9f031c2349b62cfdf9f7e0cd1435e60dfc6921','2026-12-24T20:08:11+00:00');
INSERT INTO "core__migrations" VALUES('pet_feeding',3,'food_and_weight_notes','6b0df5152575b489e5e7c95565df405ad1adf6f47823ba31e71d7325ee6e5f81','2026-12-24T20:08:11+00:00');
INSERT INTO "core__migrations" VALUES('pet_feeding',4,'food_taken_from_stock','9b29fdec8536f4c4c6b847f27dc9a9172988d34daa4f3a57abc05e0aebcc3499','2026-12-24T20:08:11+00:00');
INSERT INTO "core__migrations" VALUES('readiness',1,'first_tables','7c17a473095110fcb3651257f936156f2e1a7722dcb4e3ce048a8882a29b5452','2026-12-24T20:08:11+00:00');
INSERT INTO "core__migrations" VALUES('readiness',2,'drill_runs','97be34827d85596b5d388feffd943a4aae3b6fdc219b1a35009537a9f18930b8','2026-12-24T20:08:11+00:00');
INSERT INTO "core__migrations" VALUES('routines',1,'first_tables','772c30e6742afbb76e08ec4729b21ce29b9f5c16417d2638860951a748b44f34','2026-12-24T20:08:11+00:00');
INSERT INTO "core__migrations" VALUES('site_capabilities',1,'first_tables','572d6bcc2938eaae11f3e10cd8ed964ca4f21ecdb4c7bb6b42b64c99ebf5ec77','2026-12-24T20:08:11+00:00');
INSERT INTO "core__migrations" VALUES('utilities',1,'initial','54d6d071e00347965d1850938ca909d3681ee4cf7879c41be4f259fc06ae438f','2026-12-24T20:08:11+00:00');
INSERT INTO "core__migrations" VALUES('utilities',2,'last_four_digits','d646555bcae95ca953799894527a6f211b087715d635adc55468035854ac551a','2026-12-24T20:08:11+00:00');
INSERT INTO "core__migrations" VALUES('vehicle_running',1,'update_tables','d24121d2bcfbb48a97dc7b12edca4793aff3f9fd1a0b88b7eca9e900016da938','2026-12-24T20:08:11+00:00');
INSERT INTO "core__migrations" VALUES('vehicle_running',2,'fuel_and_complete_months','b87f0a89e6995bf03d6bc53c487deb19c7fc79d60e8b0f1dfd5a1a958b71b579','2026-12-24T20:08:11+00:00');
INSERT INTO "core__migrations" VALUES('vehicle_running',3,'notes_on_charts','e5d410349ac758d88cd494d34f7cae7bd86f832acbf3abbd1e5b4c1c0f137de4','2026-12-24T20:08:11+00:00');
INSERT INTO "core__migrations" VALUES('vehicle_running',4,'leave_days_out','2fb29bc3459420dc9471af40802e126c6e4d6c49a71b708b6eed3b66cd243e19','2026-12-24T20:08:11+00:00');
INSERT INTO "core__migrations" VALUES('wine',1,'first_tables','610b47af3338c6b9f996e647ebb49e391050dda391a7a7e6ebfdc659f62858e3','2026-12-24T20:08:11+00:00');
INSERT INTO "core__migrations" VALUES('wins',1,'first_tables','9e5e75f6a031fe6c35c6eb396c060d4953a01cd32e99e6e49c73fc1f412172b5','2026-12-24T20:08:11+00:00');
CREATE TABLE core__modules (
    name TEXT PRIMARY KEY,
    version TEXT NOT NULL,
    enabled INTEGER NOT NULL DEFAULT 1,
    first_seen_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);
INSERT INTO "core__modules" VALUES('people','1.0.0',1,'2026-12-24T20:08:12+00:00','2026-12-24T20:08:12+00:00');
INSERT INTO "core__modules" VALUES('stock','1.0.0',1,'2026-12-24T20:08:12+00:00','2026-12-24T20:08:12+00:00');
INSERT INTO "core__modules" VALUES('vehicles','1.0.0',1,'2026-12-24T20:08:12+00:00','2026-12-24T20:08:12+00:00');
INSERT INTO "core__modules" VALUES('bills_insurance','1.0.0',1,'2026-12-24T20:08:12+00:00','2026-12-24T20:08:12+00:00');
INSERT INTO "core__modules" VALUES('collections','1.0.0',1,'2026-12-24T20:08:12+00:00','2026-12-24T20:08:12+00:00');
INSERT INTO "core__modules" VALUES('documents','1.0.0',1,'2026-12-24T20:08:12+00:00','2026-12-24T20:08:12+00:00');
INSERT INTO "core__modules" VALUES('garden','1.1.0',1,'2026-12-24T20:08:12+00:00','2026-12-24T20:08:12+00:00');
INSERT INTO "core__modules" VALUES('grab_list','1.0.0',0,'2026-12-24T20:08:12+00:00','2026-12-24T20:08:12+00:00');
INSERT INTO "core__modules" VALUES('home_care','1.1.0',1,'2026-12-24T20:08:12+00:00','2026-12-24T20:08:12+00:00');
INSERT INTO "core__modules" VALUES('home_inventory','1.0.0',0,'2026-12-24T20:08:12+00:00','2026-12-24T20:08:12+00:00');
INSERT INTO "core__modules" VALUES('home_layout','1.1.0',1,'2026-12-24T20:08:12+00:00','2026-12-24T20:08:12+00:00');
INSERT INTO "core__modules" VALUES('lent_out','1.0.0',1,'2026-12-24T20:08:12+00:00','2026-12-24T20:08:12+00:00');
INSERT INTO "core__modules" VALUES('medical','1.0.0',1,'2026-12-24T20:08:12+00:00','2026-12-24T20:08:12+00:00');
INSERT INTO "core__modules" VALUES('medicine_doses','1.0.0',0,'2026-12-24T20:08:12+00:00','2026-12-24T20:08:12+00:00');
INSERT INTO "core__modules" VALUES('medicine_plan','1.0.0',0,'2026-12-24T20:08:12+00:00','2026-12-24T20:08:12+00:00');
INSERT INTO "core__modules" VALUES('money','1.0.0',0,'2026-12-24T20:08:12+00:00','2026-12-24T20:08:12+00:00');
INSERT INTO "core__modules" VALUES('person_visits','1.0.0',0,'2026-12-24T20:08:12+00:00','2026-12-24T20:08:12+00:00');
INSERT INTO "core__modules" VALUES('pets','1.0.0',0,'2026-12-24T20:08:12+00:00','2026-12-24T20:08:12+00:00');
INSERT INTO "core__modules" VALUES('pet_feeding','1.0.0',0,'2026-12-24T20:08:12+00:00','2026-12-24T20:08:12+00:00');
INSERT INTO "core__modules" VALUES('readiness','1.1.0',1,'2026-12-24T20:08:12+00:00','2026-12-24T20:08:12+00:00');
INSERT INTO "core__modules" VALUES('routines','1.0.0',1,'2026-12-24T20:08:12+00:00','2026-12-24T20:08:12+00:00');
INSERT INTO "core__modules" VALUES('site_capabilities','0.1.0',0,'2026-12-24T20:08:12+00:00','2026-12-24T20:08:12+00:00');
INSERT INTO "core__modules" VALUES('utilities','1.1.0',1,'2026-12-24T20:08:12+00:00','2026-12-24T20:08:12+00:00');
INSERT INTO "core__modules" VALUES('vehicle_running','1.1.0',1,'2026-12-24T20:08:12+00:00','2026-12-24T20:08:12+00:00');
INSERT INTO "core__modules" VALUES('wine','1.0.0',1,'2026-12-24T20:08:12+00:00','2026-12-24T20:08:12+00:00');
INSERT INTO "core__modules" VALUES('wins','1.0.0',0,'2026-12-24T20:08:12+00:00','2026-12-24T20:08:12+00:00');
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
    batch_id INTEGER NOT NULL REFERENCES core__helper_batches(id),
    position INTEGER NOT NULL,
    table_name TEXT NOT NULL,
    values_json TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'pending' CHECK (status IN ('pending', 'accepted', 'rejected')),
    record_id INTEGER,
    reason TEXT,
    created_at TEXT NOT NULL,
    decided_at TEXT,
    source_row INTEGER,
    source_json TEXT,
    entry_kind TEXT NOT NULL DEFAULT 'record' CHECK (entry_kind IN ('record', 'receipt_line', 'change')),
    target_revision INTEGER,
    before_json TEXT
);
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
CREATE TABLE core__seasonal_ticks (
    id INTEGER PRIMARY KEY,
    item TEXT NOT NULL CHECK (length(item) BETWEEN 3 AND 120),
    season TEXT NOT NULL CHECK (length(season) = 7),
    done_on TEXT NOT NULL,
    ticked_at TEXT NOT NULL,
    said_by TEXT NOT NULL DEFAULT 'person' CHECK (said_by = 'person'),
    undone_at TEXT
);
CREATE TABLE core__settings (
    key TEXT PRIMARY KEY,
    value TEXT NOT NULL,
    updated_at TEXT NOT NULL
);
INSERT INTO "core__settings" VALUES('household.pets','0','2026-12-24T20:08:12+00:00');
INSERT INTO "core__settings" VALUES('household.country','"United Kingdom"','2026-12-24T20:08:12+00:00');
INSERT INTO "core__settings" VALUES('household.region','"England"','2026-12-24T20:08:12+00:00');
INSERT INTO "core__settings" VALUES('household.home_type','"apartment"','2026-12-24T20:08:12+00:00');
INSERT INTO "core__settings" VALUES('household.storeys','1','2026-12-24T20:08:12+00:00');
INSERT INTO "core__settings" VALUES('household.mobility_needs','false','2026-12-24T20:08:12+00:00');
INSERT INTO "core__settings" VALUES('household.hazards','["flood", "snow", "storm"]','2026-12-24T20:08:12+00:00');
INSERT INTO "core__settings" VALUES('backups.second_copy','false','2026-12-24T20:08:12+00:00');
INSERT INTO "core__settings" VALUES('setup.done','true','2026-12-24T20:08:12+00:00');
CREATE TABLE core__sharing_choices (
    table_name TEXT NOT NULL,
    column_name TEXT NOT NULL DEFAULT '',
    choice TEXT NOT NULL CHECK (choice IN ('local', 'shared_not_private', 'kinds', 'shared')),
    updated_at TEXT NOT NULL,
    PRIMARY KEY (table_name, column_name)
);
CREATE TABLE core__shopping_lines (
    id INTEGER PRIMARY KEY,
    item_id INTEGER,
    words TEXT NOT NULL CHECK (length(words) BETWEEN 1 AND 80),
    amount TEXT,
    unit TEXT,
    picked INTEGER NOT NULL DEFAULT 0 CHECK (picked IN (0, 1)),
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    removed_at TEXT,
    sent_batch INTEGER REFERENCES core__helper_batches (id)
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
INSERT INTO "core__sync_changes" VALUES(1,1,'4b437931fdb9141917d7d98dc4fe9d0d','create','people__people','6dee9fe3-5ff4-435b-90d2-e42a36551e20','',0,1,'["lives_here", "name"]','{"address": null, "birthday": null, "email": null, "lives_here": 1, "name": "Sam Taylor", "notes": null, "other_phone": null, "phone": null, "relationship": null}','[]',0,1,'2026-12-24T20:08:12+00:00');
INSERT INTO "core__sync_changes" VALUES(2,1,'2a5abe6d8fe4f8132e232bb3a25f5f1f','update','people__people','6dee9fe3-5ff4-435b-90d2-e42a36551e20','',1,2,'["birthday", "email", "notes", "phone", "relationship"]','{"birthday": "1993-07-25", "email": "sam.taylor@example.com", "notes": "Works at Initech. In the office on Tuesdays and Thursdays, at home otherwise.", "phone": "07700 900123", "relationship": "other"}','[]',0,1,'2026-12-24T20:08:12+00:00');
INSERT INTO "core__sync_changes" VALUES(3,1,'f46261e987cf951bbb34928479fb0718','create','people__people','ab6939f0-3cfc-4903-a771-903c6c1433ea','',0,1,'["address", "lives_here", "name", "notes", "relationship"]','{"address": "Leeds", "birthday": null, "email": null, "lives_here": 0, "name": "Chris Taylor", "notes": "Sam''s brother. Number still to add.", "other_phone": null, "phone": null, "relationship": "family"}','[]',0,1,'2026-12-24T20:08:12+00:00');
INSERT INTO "core__sync_changes" VALUES(4,1,'82cf9e026bb18cecae44877d50ac7ba1','create','people__people','9540a88f-5f7c-49d1-8868-3fe5e31f40fa','',0,1,'["email", "lives_here", "name", "notes", "phone", "relationship"]','{"address": null, "birthday": null, "email": "priya.shah@example.com", "lives_here": 0, "name": "Priya Shah", "notes": "Lives two streets away. Has a spare key.", "other_phone": null, "phone": "07700 900456", "relationship": "friend"}','[]',0,1,'2026-12-24T20:08:12+00:00');
INSERT INTO "core__sync_changes" VALUES(5,1,'630ee63076a156aa5189256efde8283a','create','people__people','6f8557a3-8da6-401c-a8a3-5856f9329f57','',0,1,'["address", "lives_here", "name", "phone", "relationship"]','{"address": "Flat 4, downstairs", "birthday": null, "email": null, "lives_here": 0, "name": "Mr Okafor", "notes": null, "other_phone": null, "phone": "020 7946 0123", "relationship": "neighbour"}','[]',0,1,'2026-12-24T20:08:12+00:00');
INSERT INTO "core__sync_changes" VALUES(6,1,'4b4f3054ed57a769fafad148544da30d','create','people__people','cc595e04-aa7f-4921-b3f7-cbb62df9059d','',0,1,'["lives_here", "name", "notes", "phone", "relationship"]','{"address": null, "birthday": null, "email": null, "lives_here": 0, "name": "Northgate Lettings", "notes": "Landlord''s agent. Emergency repairs line, day or night.", "other_phone": null, "phone": "0161 496 0000", "relationship": "professional"}','[]',0,1,'2026-12-24T20:08:12+00:00');
INSERT INTO "core__sync_changes" VALUES(7,1,'08241f9bb5ef977d363761f6e28193a9','create','people__people','9410437b-2db5-4b5b-8e9e-f21075c11103','',0,1,'["lives_here", "name", "notes", "phone", "relationship"]','{"address": null, "birthday": null, "email": null, "lives_here": 0, "name": "Initech", "notes": "Sam''s work.", "other_phone": null, "phone": "0161 496 0500", "relationship": "professional"}','[]',0,1,'2026-12-24T20:08:12+00:00');
INSERT INTO "core__sync_changes" VALUES(8,1,'2d37d0c162a7edd4791322be0b3a244f','create','people__people','1d067653-f9b4-40b0-b752-34595c3d6e91','',0,1,'["lives_here", "name", "phone"]','{"address": null, "birthday": null, "email": null, "lives_here": 0, "name": "Example Water UK", "notes": null, "other_phone": null, "phone": "07700 900790", "relationship": null}','[]',0,1,'2026-12-24T20:08:12+00:00');
INSERT INTO "core__sync_changes" VALUES(9,1,'117d8386c3f398831b31eb555d82cc63','create','people__people','7008a689-09e3-49e5-b05a-6a36b2acd3f6','',0,1,'["lives_here", "name", "phone"]','{"address": null, "birthday": null, "email": null, "lives_here": 0, "name": "Example Water Faults UK", "notes": null, "other_phone": null, "phone": "07700 900791", "relationship": null}','[]',0,1,'2026-12-24T20:08:12+00:00');
INSERT INTO "core__sync_changes" VALUES(10,1,'cebc384b68299e2dd5c3e9e6a0206d93','create','people__roles','deea6cfe-4f7c-4e5b-9747-2dc3a82ab23e','',0,1,'["person", "priority", "role"]','{"notes": null, "person": "ab6939f0-3cfc-4903-a771-903c6c1433ea", "priority": 1, "role": "emergency_contact"}','[]',0,1,'2026-12-24T20:08:12+00:00');
INSERT INTO "core__sync_changes" VALUES(11,1,'62d253f290f1b8fb0e0ba6b8dea6c73c','create','people__roles','10f2ba2b-e925-4d72-91c1-f5998b31ed1a','',0,1,'["person", "priority", "role"]','{"notes": null, "person": "9540a88f-5f7c-49d1-8868-3fe5e31f40fa", "priority": 2, "role": "key_holder"}','[]',0,1,'2026-12-24T20:08:12+00:00');
INSERT INTO "core__sync_changes" VALUES(12,1,'b626f686ae93681bcefb5477b4499384','create','people__roles','3c92ba16-ddea-4076-8093-8248d9e2d7b0','',0,1,'["person", "priority", "role"]','{"notes": null, "person": "6f8557a3-8da6-401c-a8a3-5856f9329f57", "priority": 3, "role": "neighbour"}','[]',0,1,'2026-12-24T20:08:12+00:00');
INSERT INTO "core__sync_changes" VALUES(13,1,'62b7d35496e6cffaf7097adfaf8585fa','create','people__roles','836faf3f-2199-452b-9523-4389b74c39a2','',0,1,'["notes", "person", "priority", "role"]','{"notes": "Landlord: leaks, heating, broken locks.", "person": "cc595e04-aa7f-4921-b3f7-cbb62df9059d", "priority": 4, "role": "other"}','[]',0,1,'2026-12-24T20:08:12+00:00');
INSERT INTO "core__sync_changes" VALUES(14,1,'b0ab0fbc84c4066f422952a32bb879fc','create','people__roles','0f7b23bc-1a7d-4a25-a747-6191236f79c7','',0,1,'["person", "priority", "role"]','{"notes": null, "person": "9410437b-2db5-4b5b-8e9e-f21075c11103", "priority": 5, "role": "workplace"}','[]',0,1,'2026-12-24T20:08:12+00:00');
INSERT INTO "core__sync_changes" VALUES(15,1,'3f7ffc8c871903979e78ef80d15dc634','create','stock__places','a384652e-2ed2-4b52-a1e0-28a18b298401','',0,1,'["name"]','{"floor": null, "inside": null, "name": "Kitchen", "notes": null, "sleeping": null, "window_exit": null}','[]',0,1,'2026-12-24T20:08:12+00:00');
INSERT INTO "core__sync_changes" VALUES(16,1,'61c2f18ab78aacfc1e17e0ea5d9c1f54','create','stock__places','3702a0e0-4aa9-4c0b-9ae2-e6badb9d6d10','',0,1,'["name"]','{"floor": null, "inside": null, "name": "Hall", "notes": null, "sleeping": null, "window_exit": null}','[]',0,1,'2026-12-24T20:08:12+00:00');
INSERT INTO "core__sync_changes" VALUES(17,1,'3afa1fe6883b0b583dda61ada4059d5b','create','stock__places','f267c8a1-fa7b-45fd-87f1-24a47bf4d8ae','',0,1,'["name"]','{"floor": null, "inside": null, "name": "Outside", "notes": null, "sleeping": null, "window_exit": null}','[]',0,1,'2026-12-24T20:08:12+00:00');
INSERT INTO "core__sync_changes" VALUES(18,1,'936d06b8bff2c199a6695ffd54753759','create','stock__places','73b41f75-ffb8-4637-be33-20c56e24da78','',0,1,'["inside", "name"]','{"floor": null, "inside": "a384652e-2ed2-4b52-a1e0-28a18b298401", "name": "Kitchen cupboard", "notes": null, "sleeping": null, "window_exit": null}','[]',0,1,'2026-12-24T20:08:12+00:00');
INSERT INTO "core__sync_changes" VALUES(19,1,'1e38db00356e6e671439fcd317cf9b72','create','stock__places','01418f01-045d-43d3-81dc-8786aa5ff92a','',0,1,'["inside", "name"]','{"floor": null, "inside": "a384652e-2ed2-4b52-a1e0-28a18b298401", "name": "Under the sink", "notes": null, "sleeping": null, "window_exit": null}','[]',0,1,'2026-12-24T20:08:12+00:00');
INSERT INTO "core__sync_changes" VALUES(20,1,'a3ffdc6ac58ce09dd3ddc4710051d2cb','create','stock__places','a8b05f2c-1236-4dd4-8508-5cb2e053ee35','',0,1,'["inside", "name", "notes"]','{"floor": null, "inside": "3702a0e0-4aa9-4c0b-9ae2-e6badb9d6d10", "name": "Hall cupboard", "notes": "Next to the boiler.", "sleeping": null, "window_exit": null}','[]',0,1,'2026-12-24T20:08:12+00:00');
INSERT INTO "core__sync_changes" VALUES(21,1,'617e139892019ad1b1b359253317cee7','create','stock__places','212bb59f-1965-4a41-a6ea-c0bb17c63eeb','',0,1,'["inside", "name"]','{"floor": null, "inside": "f267c8a1-fa7b-45fd-87f1-24a47bf4d8ae", "name": "Bike shed", "notes": null, "sleeping": null, "window_exit": null}','[]',0,1,'2026-12-24T20:08:12+00:00');
INSERT INTO "core__sync_changes" VALUES(22,1,'f4d9cdb9b62ad388f2dcd1ef35982975','create','stock__places','2ae77708-4b76-4ef8-a442-531463ca8e4a','',0,1,'["inside", "name"]','{"floor": null, "inside": "a384652e-2ed2-4b52-a1e0-28a18b298401", "name": "Windowsill", "notes": null, "sleeping": null, "window_exit": null}','[]',0,1,'2026-12-24T20:08:12+00:00');
INSERT INTO "core__sync_changes" VALUES(23,1,'2ca3b031de61f3c7bacd2adf57296403','create','stock__connections','3fe1850b-160a-4292-80f8-ee3e35dbc0f8','',0,1,'["connects_to", "kind", "place"]','{"connects_to": "a384652e-2ed2-4b52-a1e0-28a18b298401", "destination": null, "kind": "door", "notes": null, "place": "3702a0e0-4aa9-4c0b-9ae2-e6badb9d6d10"}','[]',0,1,'2026-12-24T20:08:12+00:00');
INSERT INTO "core__sync_changes" VALUES(24,1,'7453192f7605a2cb05fbddf6bfe4a9a3','create','stock__connections','91d0979a-0453-4d70-95ca-183bc6b12b7b','',0,1,'["connects_to", "kind", "notes", "place"]','{"connects_to": "f267c8a1-fa7b-45fd-87f1-24a47bf4d8ae", "destination": null, "kind": "outside_door", "notes": "Front door.", "place": "3702a0e0-4aa9-4c0b-9ae2-e6badb9d6d10"}','[]',0,1,'2026-12-24T20:08:12+00:00');
INSERT INTO "core__sync_changes" VALUES(25,1,'0e451d2f5d00f3855c3a76f36255691a','create','stock__items','8736c06e-adeb-4e72-8112-df991e5951ef','',0,1,'["category", "drinking", "minimum", "name", "quantity", "unit"]','{"category": "water", "drinking": 1, "expires": null, "minimum": 9.0, "name": "Bottled water (6 x 2 L)", "notes": null, "place": null, "quantity": 0.0, "unit": "litres"}','[]',0,1,'2026-12-24T20:08:12+00:00');
INSERT INTO "core__sync_changes" VALUES(26,1,'0e451d2f5d00f3855c3a76f36255691a','create','stock__lots','278a68b8-e709-443f-806f-4ae828bb1e0e','',0,1,'["expires", "item", "place", "quantity", "unit"]','{"expires": "2027-08-21", "item": "8736c06e-adeb-4e72-8112-df991e5951ef", "notes": null, "place": "a8b05f2c-1236-4dd4-8508-5cb2e053ee35", "quantity": 0.0, "unit": "litres"}','[]',0,1,'2026-12-24T20:08:12+00:00');
INSERT INTO "core__sync_changes" VALUES(27,1,'d30fdb01551d43b113248ed8f06fed9a','create','stock__items','a2e5370c-1d62-4173-b538-1ef21b8650a9','',0,1,'["category", "drinking", "name", "notes", "quantity", "unit"]','{"category": "water", "drinking": 0, "expires": null, "minimum": null, "name": "Distilled water (for the iron)", "notes": "For the steam iron. Not for drinking.", "place": null, "quantity": 1.0, "unit": "litres"}','[]',0,1,'2026-12-24T20:08:12+00:00');
INSERT INTO "core__sync_changes" VALUES(28,1,'d30fdb01551d43b113248ed8f06fed9a','create','stock__lots','b2a91a79-8aa5-4719-8461-0eae5ab91819','',0,1,'["item", "place", "quantity", "unit"]','{"expires": null, "item": "a2e5370c-1d62-4173-b538-1ef21b8650a9", "notes": null, "place": "01418f01-045d-43d3-81dc-8786aa5ff92a", "quantity": 1.0, "unit": "litres"}','[]',0,1,'2026-12-24T20:08:12+00:00');
INSERT INTO "core__sync_changes" VALUES(29,1,'015fc122f5d96387240ee2ebb0c5fb30','create','stock__items','a8d761f8-45ae-4aa6-9a16-7c83d1f20edf','',0,1,'["category", "expires", "minimum", "name", "quantity", "unit"]','{"category": "pantry", "drinking": null, "expires": "2027-06-22", "minimum": 2.0, "name": "Gluten-free pasta", "notes": null, "place": null, "quantity": 2.0, "unit": "packs"}','[]',0,1,'2026-12-24T20:08:12+00:00');
INSERT INTO "core__sync_changes" VALUES(30,1,'015fc122f5d96387240ee2ebb0c5fb30','create','stock__lots','092fe168-c722-4bce-bd1a-58224935242e','',0,1,'["expires", "item", "place", "quantity", "unit"]','{"expires": "2027-06-22", "item": "a8d761f8-45ae-4aa6-9a16-7c83d1f20edf", "notes": null, "place": "73b41f75-ffb8-4637-be33-20c56e24da78", "quantity": 2.0, "unit": "packs"}','[]',0,1,'2026-12-24T20:08:12+00:00');
INSERT INTO "core__sync_changes" VALUES(31,1,'5a1df4b8868ca217a084de893e79ffc3','create','stock__items','94a75fa5-8191-47dd-a196-7cfc19e0f6ed','',0,1,'["category", "expires", "minimum", "name", "quantity", "unit"]','{"category": "pantry", "drinking": null, "expires": "2027-11-09", "minimum": 4.0, "name": "Tinned soup", "notes": null, "place": null, "quantity": 4.0, "unit": "tins"}','[]',0,1,'2026-12-24T20:08:12+00:00');
INSERT INTO "core__sync_changes" VALUES(32,1,'5a1df4b8868ca217a084de893e79ffc3','create','stock__lots','93cafd21-eb88-4630-8efc-0fb4ff6c881c','',0,1,'["expires", "item", "place", "quantity", "unit"]','{"expires": "2027-11-09", "item": "94a75fa5-8191-47dd-a196-7cfc19e0f6ed", "notes": null, "place": "73b41f75-ffb8-4637-be33-20c56e24da78", "quantity": 4.0, "unit": "tins"}','[]',0,1,'2026-12-24T20:08:12+00:00');
INSERT INTO "core__sync_changes" VALUES(33,1,'ad7b1a5c10ec4003f205031336b21b77','create','stock__items','f6c45857-a8aa-4b32-96c0-f97d1ec4c4b2','',0,1,'["category", "minimum", "name", "quantity", "unit"]','{"category": "pantry", "drinking": null, "expires": null, "minimum": 1.0, "name": "Oat milk", "notes": null, "place": null, "quantity": 0.0, "unit": "cartons"}','[]',0,1,'2026-12-24T20:08:12+00:00');
INSERT INTO "core__sync_changes" VALUES(34,1,'ad7b1a5c10ec4003f205031336b21b77','create','stock__lots','cb0c7709-73f1-4684-b3d6-cd1dd261a35b','',0,1,'["expires", "item", "place", "quantity", "unit"]','{"expires": "2026-12-30", "item": "f6c45857-a8aa-4b32-96c0-f97d1ec4c4b2", "notes": null, "place": "73b41f75-ffb8-4637-be33-20c56e24da78", "quantity": 0.0, "unit": "cartons"}','[]',0,1,'2026-12-24T20:08:12+00:00');
INSERT INTO "core__sync_changes" VALUES(35,1,'aac997240e58bd32dbf1b95310597282','create','stock__items','ce161a0f-6e91-40cb-a734-b3688bc6c9c0','',0,1,'["category", "expires", "minimum", "name", "quantity", "unit"]','{"category": "first_aid", "drinking": null, "expires": "2027-05-23", "minimum": 1.0, "name": "Paracetamol", "notes": null, "place": null, "quantity": 1.0, "unit": "packs"}','[]',0,1,'2026-12-24T20:08:12+00:00');
INSERT INTO "core__sync_changes" VALUES(36,1,'aac997240e58bd32dbf1b95310597282','create','stock__lots','e46ece64-5ab1-4c83-8859-f7f97424ac0d','',0,1,'["expires", "item", "place", "quantity", "unit"]','{"expires": "2027-05-23", "item": "ce161a0f-6e91-40cb-a734-b3688bc6c9c0", "notes": null, "place": "73b41f75-ffb8-4637-be33-20c56e24da78", "quantity": 1.0, "unit": "packs"}','[]',0,1,'2026-12-24T20:08:12+00:00');
INSERT INTO "core__sync_changes" VALUES(37,1,'ab3aa4c5cf3e3ccbaea987d8ffa5e21e','create','stock__items','78127e59-f751-4b8d-be4e-a6872c5ab586','',0,1,'["category", "name", "quantity", "unit"]','{"category": "first_aid", "drinking": null, "expires": null, "minimum": null, "name": "Plasters", "notes": null, "place": null, "quantity": 20.0, "unit": "plasters"}','[]',0,1,'2026-12-24T20:08:12+00:00');
INSERT INTO "core__sync_changes" VALUES(38,1,'ab3aa4c5cf3e3ccbaea987d8ffa5e21e','create','stock__lots','8d8a6eab-918a-4ae6-bf9e-f5b32b1b0ba2','',0,1,'["item", "place", "quantity", "unit"]','{"expires": null, "item": "78127e59-f751-4b8d-be4e-a6872c5ab586", "notes": null, "place": "73b41f75-ffb8-4637-be33-20c56e24da78", "quantity": 20.0, "unit": "plasters"}','[]',0,1,'2026-12-24T20:08:12+00:00');
INSERT INTO "core__sync_changes" VALUES(39,1,'819224d55b01dcd60db16aa3a0a65825','create','stock__items','ad7ef2a8-8345-44a4-afc1-1210709a507a','',0,1,'["category", "minimum", "name", "quantity", "unit"]','{"category": "power", "drinking": null, "expires": null, "minimum": 1.0, "name": "Torch", "notes": null, "place": null, "quantity": 1.0, "unit": "torches"}','[]',0,1,'2026-12-24T20:08:12+00:00');
INSERT INTO "core__sync_changes" VALUES(40,1,'819224d55b01dcd60db16aa3a0a65825','create','stock__lots','1ae494fd-125f-4483-a027-07e4f885e776','',0,1,'["item", "place", "quantity", "unit"]','{"expires": null, "item": "ad7ef2a8-8345-44a4-afc1-1210709a507a", "notes": null, "place": "a8b05f2c-1236-4dd4-8508-5cb2e053ee35", "quantity": 1.0, "unit": "torches"}','[]',0,1,'2026-12-24T20:08:12+00:00');
INSERT INTO "core__sync_changes" VALUES(41,1,'d9de7de9d47b5c77a21b55bbd6a41e54','create','stock__items','70529f9e-46f4-4b5e-a14a-421e3974f684','',0,1,'["category", "minimum", "name", "quantity", "unit"]','{"category": "power", "drinking": null, "expires": null, "minimum": 4.0, "name": "AA batteries", "notes": null, "place": null, "quantity": 2.0, "unit": "batteries"}','[]',0,1,'2026-12-24T20:08:12+00:00');
INSERT INTO "core__sync_changes" VALUES(42,1,'d9de7de9d47b5c77a21b55bbd6a41e54','create','stock__lots','c7474d5c-c046-431e-9f24-6f1cfac1084f','',0,1,'["item", "place", "quantity", "unit"]','{"expires": null, "item": "70529f9e-46f4-4b5e-a14a-421e3974f684", "notes": null, "place": "a8b05f2c-1236-4dd4-8508-5cb2e053ee35", "quantity": 2.0, "unit": "batteries"}','[]',0,1,'2026-12-24T20:08:12+00:00');
INSERT INTO "core__sync_changes" VALUES(43,1,'e239e7b35685352dbda567324acce655','create','stock__items','3e41d6dd-af16-4ed2-b9b5-a60f52380d4b','',0,1,'["category", "minimum", "name", "quantity", "unit"]','{"category": "cleaning", "drinking": null, "expires": null, "minimum": 1.0, "name": "Washing-up liquid", "notes": null, "place": null, "quantity": 1.0, "unit": "bottles"}','[]',0,1,'2026-12-24T20:08:12+00:00');
INSERT INTO "core__sync_changes" VALUES(44,1,'e239e7b35685352dbda567324acce655','create','stock__lots','24dc2121-5f7c-429b-a2f2-d2c1b605e8fb','',0,1,'["item", "place", "quantity", "unit"]','{"expires": null, "item": "3e41d6dd-af16-4ed2-b9b5-a60f52380d4b", "notes": null, "place": "01418f01-045d-43d3-81dc-8786aa5ff92a", "quantity": 1.0, "unit": "bottles"}','[]',0,1,'2026-12-24T20:08:12+00:00');
INSERT INTO "core__sync_changes" VALUES(45,1,'6bddc83cc29e2bd9aa4bef9afaf55b2d','create','stock__items','ccbdbde3-aa13-4a99-9f34-25286fc11b70','',0,1,'["category", "minimum", "name", "quantity", "unit"]','{"category": "other", "drinking": null, "expires": null, "minimum": 1.0, "name": "Bike inner tube", "notes": null, "place": null, "quantity": 1.0, "unit": "tubes"}','[]',0,1,'2026-12-24T20:08:12+00:00');
INSERT INTO "core__sync_changes" VALUES(46,1,'6bddc83cc29e2bd9aa4bef9afaf55b2d','create','stock__lots','a3ce91cf-201d-4f71-8331-2258e8048601','',0,1,'["item", "place", "quantity", "unit"]','{"expires": null, "item": "ccbdbde3-aa13-4a99-9f34-25286fc11b70", "notes": null, "place": "212bb59f-1965-4a41-a6ea-c0bb17c63eeb", "quantity": 1.0, "unit": "tubes"}','[]',0,1,'2026-12-24T20:08:12+00:00');
INSERT INTO "core__sync_changes" VALUES(47,1,'dfdd25fb3fa72c3dd5e46a24408734fe','create','stock__items','7fc2ef42-17ef-4e9a-b769-89f221950f55','',0,1,'["category", "name", "quantity", "unit"]','{"category": "hardware", "drinking": null, "expires": null, "minimum": null, "name": "Picture hooks", "notes": null, "place": null, "quantity": 1.0, "unit": "packs"}','[]',0,1,'2026-12-24T20:08:12+00:00');
INSERT INTO "core__sync_changes" VALUES(48,1,'dfdd25fb3fa72c3dd5e46a24408734fe','create','stock__lots','7568ced9-7876-48fb-8add-7cb4b026b760','',0,1,'["item", "place", "quantity", "unit"]','{"expires": null, "item": "7fc2ef42-17ef-4e9a-b769-89f221950f55", "notes": null, "place": "a8b05f2c-1236-4dd4-8508-5cb2e053ee35", "quantity": 1.0, "unit": "packs"}','[]',0,1,'2026-12-24T20:08:12+00:00');
INSERT INTO "core__sync_changes" VALUES(49,1,'8bb3be84782fd9a715271ff27b8a6bde','create','stock__movements','1c207e53-1b83-48aa-81f9-01aacf1830d7','',0,1,'["amount", "currency", "happened_on", "item", "lot", "notes", "paid_total", "price_basis", "reason", "unit"]','{"amount": 12.0, "expires": null, "happened_on": "2026-12-16", "item": "8736c06e-adeb-4e72-8112-df991e5951ef", "lot": "278a68b8-e709-443f-806f-4ae828bb1e0e", "notes": "After the storm warning on the news.", "place": null, "reason": "bought", "unit": "litres"}','["currency", "paid_total", "price", "price_basis"]',0,1,'2026-12-24T20:08:12+00:00');
INSERT INTO "core__sync_changes" VALUES(50,1,'8bb3be84782fd9a715271ff27b8a6bde','update','stock__lots','278a68b8-e709-443f-806f-4ae828bb1e0e','',1,2,'["quantity"]','{"quantity": 12.0}','[]',1,1,'2026-12-24T20:08:12+00:00');
INSERT INTO "core__sync_changes" VALUES(51,1,'8bb3be84782fd9a715271ff27b8a6bde','update','stock__items','8736c06e-adeb-4e72-8112-df991e5951ef','',1,2,'["expires", "quantity"]','{"expires": "2027-08-21", "quantity": 12.0}','[]',1,1,'2026-12-24T20:08:12+00:00');
INSERT INTO "core__sync_changes" VALUES(52,1,'0a70e18af54c4349fe02376c920a5b76','create','stock__movements','de53a506-a431-4c54-b2c8-a494694f6365','',0,1,'["amount", "currency", "happened_on", "item", "lot", "paid_total", "price_basis", "reason", "unit"]','{"amount": 1.0, "expires": null, "happened_on": "2026-12-21", "item": "94a75fa5-8191-47dd-a196-7cfc19e0f6ed", "lot": "93cafd21-eb88-4630-8efc-0fb4ff6c881c", "notes": null, "place": null, "reason": "used", "unit": "tins"}','["currency", "paid_total", "price", "price_basis"]',0,1,'2026-12-24T20:08:12+00:00');
INSERT INTO "core__sync_changes" VALUES(53,1,'0a70e18af54c4349fe02376c920a5b76','update','stock__lots','93cafd21-eb88-4630-8efc-0fb4ff6c881c','',1,2,'["quantity"]','{"quantity": 3.0}','[]',1,1,'2026-12-24T20:08:12+00:00');
INSERT INTO "core__sync_changes" VALUES(54,1,'0a70e18af54c4349fe02376c920a5b76','update','stock__items','94a75fa5-8191-47dd-a196-7cfc19e0f6ed','',1,2,'["quantity"]','{"quantity": 3.0}','[]',1,1,'2026-12-24T20:08:12+00:00');
INSERT INTO "core__sync_changes" VALUES(55,1,'4f35a330155a1e39e5606ad82f74e46c','create','stock__movements','7ce455c5-12c1-411e-89c0-f9f2634cb97e','',0,1,'["amount", "currency", "happened_on", "item", "lot", "paid_total", "price", "price_basis", "reason", "unit"]','{"amount": 2.0, "expires": null, "happened_on": "2026-12-23", "item": "f6c45857-a8aa-4b32-96c0-f97d1ec4c4b2", "lot": "cb0c7709-73f1-4684-b3d6-cd1dd261a35b", "notes": null, "place": null, "reason": "bought", "unit": "cartons"}','["currency", "paid_total", "price", "price_basis"]',0,1,'2026-12-24T20:08:12+00:00');
INSERT INTO "core__sync_changes" VALUES(56,1,'4f35a330155a1e39e5606ad82f74e46c','update','stock__lots','cb0c7709-73f1-4684-b3d6-cd1dd261a35b','',1,2,'["quantity"]','{"quantity": 2.0}','[]',1,1,'2026-12-24T20:08:12+00:00');
INSERT INTO "core__sync_changes" VALUES(57,1,'4f35a330155a1e39e5606ad82f74e46c','update','stock__items','f6c45857-a8aa-4b32-96c0-f97d1ec4c4b2','',1,2,'["expires", "quantity"]','{"expires": "2026-12-30", "quantity": 2.0}','[]',1,1,'2026-12-24T20:08:12+00:00');
INSERT INTO "core__sync_changes" VALUES(58,1,'c552470f1472af5e9c178d7c0edd9ff5','create','medical__kits','269b0eaf-c95e-4174-84b5-16cc44c61e63','',0,1,'["kept", "last_checked", "name", "place"]','{"kept": "home", "last_checked": "2026-12-04", "name": "Small first aid kit", "next_check": null, "notes": null, "place": "73b41f75-ffb8-4637-be33-20c56e24da78"}','[]',0,1,'2026-12-24T20:08:12+00:00');
INSERT INTO "core__sync_changes" VALUES(59,1,'092e628bcd3cf542a6d19b5d4033b5e2','create','medical__kit_checks','8e9c6a12-17c1-4d49-adfc-3e3993e58b31','',0,1,'["checked_by", "checked_on", "kit", "notes"]','{"checked_by": "6dee9fe3-5ff4-435b-90d2-e42a36551e20", "checked_on": "2026-12-04", "kit": "269b0eaf-c95e-4174-84b5-16cc44c61e63", "next_check": null, "notes": "Checked supplies; next check date not chosen yet."}','[]',0,1,'2026-12-24T20:08:12+00:00');
INSERT INTO "core__sync_changes" VALUES(60,1,'3f4455662c671f38f4ab84aa38128ef5','create','home_layout__exits','d1404c95-548a-45f5-ba55-3f668a91bb68','',0,1,'["floor", "name", "place", "route"]','{"access_hint": null, "floor": "Second floor", "name": "Flat door", "notes": null, "place": "3702a0e0-4aa9-4c0b-9ae2-e6badb9d6d10", "route": "Out of the flat door and down the shared stairs to the street door."}','[]',0,1,'2026-12-24T20:08:12+00:00');
INSERT INTO "core__sync_changes" VALUES(61,1,'1dc6a1e3e0b4b6f7095eb05fddec5cdb','create','home_layout__meters','7ff1d61f-2c2c-47ef-9ea1-b3c2a3b8a3d7','',0,1,'["how_to_find", "kind", "name", "place"]','{"access_hint": null, "how_to_find": "Inside the kitchen cupboard.", "kind": "water", "name": "Flat water meter", "place": "73b41f75-ffb8-4637-be33-20c56e24da78"}','[]',0,1,'2026-12-24T20:08:12+00:00');
INSERT INTO "core__sync_changes" VALUES(62,1,'327fb5f48c06fe00a8af9d36b69825dc','create','vehicles__vehicles','6bddc19c-4e88-4034-8300-9c19b43c0776','',0,1,'["name", "notes", "registration_due"]','{"emergency_kit": null, "name": "Small car", "notes": "Parked on the street outside the flats.", "parked_at": null, "registration_due": "2027-04-13", "roadside_contact": null}','["registration"]',0,1,'2026-12-24T20:08:12+00:00');
INSERT INTO "core__sync_changes" VALUES(63,1,'42eb3eed43db527d031ea3e99879dc48','create','vehicles__services','4661206b-ca08-4ced-8fa9-dd15806c5685','',0,1,'["last_done", "name", "next_due", "vehicle"]','{"last_done": "2026-01-13", "name": "MOT test", "next_due": "2027-01-13", "notes": null, "vehicle": "6bddc19c-4e88-4034-8300-9c19b43c0776"}','[]',0,1,'2026-12-24T20:08:12+00:00');
INSERT INTO "core__sync_changes" VALUES(64,1,'af47a6dd634dc3d8941b95a193521201','create','vehicle_running__readings','a5976b0a-c617-482a-b654-59bc59ea621b','',0,1,'["distance", "read_at", "unit", "vehicle"]','{"distance": 70200, "notes": null, "read_at": "2026-12-23T17:00:00", "unit": "mi", "vehicle": "6bddc19c-4e88-4034-8300-9c19b43c0776"}','[]',0,1,'2026-12-24T20:08:12+00:00');
INSERT INTO "core__sync_changes" VALUES(65,1,'945844ec8d0aa706e7dea1b3c7fe9bbf','create','vehicle_running__estimates','57cc4ab6-22ad-46a5-9cc6-220d8da6b58a','',0,1,'["amount", "kind", "quoted_on", "service"]','{"amount": 5500, "good_until": null, "kind": "other", "provider": null, "quoted_on": "2026-12-20", "scope": null, "service": "4661206b-ca08-4ced-8fa9-dd15806c5685"}','["notes"]',0,1,'2026-12-24T20:08:12+00:00');
INSERT INTO "core__sync_changes" VALUES(66,1,'44fc1f6ac8e5aac054fe92e6e4089126','create','documents__documents','1ad672e9-b8d5-4bd9-8d0e-94d6a1736384','',0,1,'["holder", "kind", "name", "place"]','{"holder": "6dee9fe3-5ff4-435b-90d2-e42a36551e20", "kind": "property", "name": "Tenancy agreement", "notes": null, "place": "a8b05f2c-1236-4dd4-8508-5cb2e053ee35", "renew_by": null}','[]',0,1,'2026-12-24T20:08:12+00:00');
INSERT INTO "core__sync_changes" VALUES(67,1,'133f57653f60932d415aebfdcf47ca20','create','documents__documents','0c2d6ac1-b65e-469d-b90e-8b22931627eb','',0,1,'["holder", "kind", "name", "renew_by"]','{"holder": "6dee9fe3-5ff4-435b-90d2-e42a36551e20", "kind": "warranty", "name": "Bicycle warranty", "notes": null, "place": null, "renew_by": "2027-04-23"}','[]',0,1,'2026-12-24T20:08:12+00:00');
INSERT INTO "core__sync_changes" VALUES(68,1,'03296f15ee15e5674eac58f37cdb36fc','create','home_care__jobs','647b1eae-c13f-4da8-89e0-c844655b03bd','',0,1,'["kind", "name", "next_due", "notes", "place", "who_does_it"]','{"kind": "heating_cooling", "last_done": null, "name": "Boiler service", "next_due": "2027-02-02", "notes": "The letting agent books the engineer and sends the date.", "place": "a8b05f2c-1236-4dd4-8508-5cb2e053ee35", "repeat_count": null, "repeat_unit": null, "who_does_it": "cc595e04-aa7f-4921-b3f7-cbb62df9059d"}','[]',0,1,'2026-12-24T20:08:12+00:00');
INSERT INTO "core__sync_changes" VALUES(69,1,'0236eb544f409919fa2a6c98530ac62d','create','home_care__jobs','ad52fbd6-489e-4944-b03a-46b576857ca2','',0,1,'["kind", "name", "who_does_it"]','{"kind": "heating_cooling", "last_done": null, "name": "Bleed the radiators", "next_due": null, "notes": null, "place": null, "repeat_count": null, "repeat_unit": null, "who_does_it": "6dee9fe3-5ff4-435b-90d2-e42a36551e20"}','[]',0,1,'2026-12-24T20:08:12+00:00');
INSERT INTO "core__sync_changes" VALUES(70,1,'403ef9cb40e732454df7ae4c5307f7f3','create','lent_out__loans','47423122-342f-45d0-8566-abcb46e07ad9','',0,1,'["borrower", "due_back", "lent_on", "name", "status"]','{"borrower": "ab6939f0-3cfc-4903-a771-903c6c1433ea", "due_back": "2026-12-22", "lent_on": "2026-12-04", "name": "Spare bike pump", "notes": null, "returned_on": null, "status": "out", "stock_item": null}','[]',0,1,'2026-12-24T20:08:12+00:00');
INSERT INTO "core__sync_changes" VALUES(71,1,'061872167e502aac268cd1b750ffa062','create','garden__beds','aef7720a-9495-4c6a-903d-d2de10120193','',0,1,'["name", "place"]','{"name": "Kitchen windowsill pot", "notes": null, "place": "2ae77708-4b76-4ef8-a442-531463ca8e4a"}','[]',0,1,'2026-12-24T20:08:12+00:00');
INSERT INTO "core__sync_changes" VALUES(72,1,'0cff796068e30f008355da3b4778be73','create','garden__crops','aeb7f105-df94-4b30-9e4e-ae3cec96897d','',0,1,'["name", "variety"]','{"name": "Parsley", "notes": null, "variety": "Example leaf"}','[]',0,1,'2026-12-24T20:08:12+00:00');
INSERT INTO "core__sync_changes" VALUES(73,1,'e101c839393aabaa16b3f03f15d41ce8','create','garden__plantings','d033c207-cbfc-4bcb-9c66-1d756df78374','',0,1,'["bed", "crop", "name", "planted_on", "quantity"]','{"bed": "aef7720a-9495-4c6a-903d-d2de10120193", "crop": "aeb7f105-df94-4b30-9e4e-ae3cec96897d", "name": "Windowsill parsley 2026", "notes": null, "planted_on": "2026-11-19", "quantity": 1}','[]',0,1,'2026-12-24T20:08:12+00:00');
INSERT INTO "core__sync_changes" VALUES(74,1,'7d7215623ff5656bd939d4dfd0d25b61','create','garden__harvests','1dc98020-c176-4a82-9f96-96ef90797c85','',0,1,'["amount", "harvested_on", "planting", "unit"]','{"amount": 1.0, "harvested_on": "2026-12-22", "notes": null, "planting": "d033c207-cbfc-4bcb-9c66-1d756df78374", "unit": "bunches"}','[]',0,1,'2026-12-24T20:08:12+00:00');
INSERT INTO "core__sync_changes" VALUES(75,1,'1c6f1d0ac23608424702bc68bbbe4054','create','garden__jobs','712e377e-56ae-46ca-a24e-3a1df675939e','',0,1,'["bed", "done", "due_on", "title"]','{"bed": "aef7720a-9495-4c6a-903d-d2de10120193", "done": 0, "done_on": null, "due_on": "2026-12-30", "notes": null, "title": "Check windowsill pot"}','[]',0,1,'2026-12-24T20:08:12+00:00');
INSERT INTO "core__sync_changes" VALUES(76,1,'9efcfc5ff912c936c3faec7c88419c75','create','wine__wines','961928bd-5b30-4581-93b3-1701a0ec5e07','',0,1,'["grape", "name", "producer", "region", "vintage"]','{"grape": "Ros\u00e9 blend", "name": "Weekend Ros\u00e9", "producer": "Example Vineyard", "region": "Fictional Valley", "vintage": 2024}','[]',0,1,'2026-12-24T20:08:12+00:00');
INSERT INTO "core__sync_changes" VALUES(77,1,'b613799b3a12f838e23a99d8b341689d','create','wine__bottles','485ced25-b206-4347-9125-c4f051b76980','',0,1,'["bought_on", "place", "quantity", "wine"]','{"bought_on": "2026-12-16", "place": "Kitchen cupboard", "price": null, "quantity": 1, "wine": "961928bd-5b30-4581-93b3-1701a0ec5e07"}','[]',0,1,'2026-12-24T20:08:12+00:00');
INSERT INTO "core__sync_changes" VALUES(78,1,'c12e3e6ae32aa29534d4283c48e11ee7','create','wine__tastings','84869d79-a7e7-45f5-81a4-c8cb5d4fc26f','',0,1,'["notes", "tasted_on", "wine"]','{"notes": "Light and easy to remember.", "tasted_on": "2026-12-21", "wine": "961928bd-5b30-4581-93b3-1701a0ec5e07"}','[]',0,1,'2026-12-24T20:08:12+00:00');
INSERT INTO "core__sync_changes" VALUES(79,1,'3a612586084bed96f291df360cdc960a','create','utilities__services','71eb866c-61c7-4076-9a9b-42f6beef5e36','',0,1,'["account_last4", "fault_contact", "kind", "meter", "name", "provider"]','{"fault_contact": "7008a689-09e3-49e5-b05a-6a36b2acd3f6", "kind": "water", "meter": "7ff1d61f-2c2c-47ef-9ea1-b3c2a3b8a3d7", "name": "Flat water", "provider": "1d067653-f9b4-40b0-b752-34595c3d6e91"}','["account_last4", "notes"]',0,1,'2026-12-24T20:08:12+00:00');
INSERT INTO "core__sync_changes" VALUES(80,1,'07cb52e110bd42e03471bc54bc672c3c','create','bills_insurance__commitments','c0e643ce-9be6-44fa-a79f-b3c5f787a49b','',0,1,'["amount", "category", "covers", "frequency", "kind", "name", "next_due", "reference_last4", "vehicle"]','{"category": "vehicle", "frequency": "yearly", "kind": "policy", "name": "Family car insurance", "next_due": "2027-01-11", "place": null, "provider": null, "vehicle": "6bddc19c-4e88-4034-8300-9c19b43c0776"}','["amount", "covers", "notes", "reference_last4"]',0,1,'2026-12-24T20:08:12+00:00');
INSERT INTO "core__sync_changes" VALUES(81,1,'47168dab3d3de670b652ef2fe6f70e4b','create','readiness__answers','d1fb5569-c815-4e29-aff2-c6ee17b96422','',0,1,'["answer", "answered_on", "note", "prompt", "review_on"]','{"answer": "not_yet", "answered_on": "2026-12-24", "note": "Choose a local warning source.", "prompt": "storm-storm-alerts", "record": null, "record_check": null, "review_on": "2027-01-23"}','[]',0,1,'2026-12-24T20:08:12+00:00');
INSERT INTO "core__sync_changes" VALUES(82,1,'7910f0c212210e22856418b6a823920f','create','readiness__answers','4303f076-513b-4ad9-bf6c-f4844ef55492','',0,1,'["answer", "answered_on", "note", "prompt", "review_on"]','{"answer": "not_yet", "answered_on": "2026-12-20", "note": "Chris is the contact, but his phone number still needs adding.", "prompt": "leaving-contact-away", "record": null, "record_check": null, "review_on": "2027-01-19"}','[]',0,1,'2026-12-24T20:08:12+00:00');
INSERT INTO "core__sync_changes" VALUES(83,1,'196a400ed5ed06784632dd383a183e6c','create','readiness__drill_runs','3b2335f1-3a88-41cd-a67f-d1f92d5cbf69','',0,1,'["practised_on", "review_on", "scenario", "scenario_version", "started_on", "status"]','{"practised_on": "2026-12-23", "review_on": "2027-12-23", "scenario": "bedroom-fire-night", "scenario_version": 1, "started_on": "2026-12-23", "status": "practised"}','[]',0,1,'2026-12-24T20:08:12+00:00');
INSERT INTO "core__sync_changes" VALUES(84,1,'5fd4814d15013d59c178686145201bbc','create','routines__routines','43275182-d253-4ee0-9394-09883c9cdf7c','',0,1,'["first_due", "name", "next_due", "paused", "place", "repeat_count", "repeat_unit"]','{"first_due": "2026-12-25", "last_done": null, "name": "Water the windowsill herbs", "next_due": "2026-12-25", "notes": null, "paused": 0, "place": "2ae77708-4b76-4ef8-a442-531463ca8e4a", "repeat_count": 3, "repeat_unit": "days", "who": null}','[]',0,1,'2026-12-24T20:08:12+00:00');
INSERT INTO "core__sync_changes" VALUES(85,1,'74dc3120aabb996bc696fecd2b2e91b9','create','routines__routines','a02bc709-da3a-40e9-8a9b-ce5df93037fe','',0,1,'["name", "paused", "place"]','{"first_due": null, "last_done": null, "name": "Defrost the freezer", "next_due": null, "notes": null, "paused": 0, "place": "a384652e-2ed2-4b52-a1e0-28a18b298401", "repeat_count": null, "repeat_unit": null, "who": null}','[]',0,1,'2026-12-24T20:08:12+00:00');
CREATE TABLE core__sync_epochs (
    epoch INTEGER PRIMARY KEY,
    started_at TEXT NOT NULL,
    reason TEXT NOT NULL,
    new_ids INTEGER NOT NULL DEFAULT 0
);
INSERT INTO "core__sync_epochs" VALUES(1,'2026-12-24T20:08:12+00:00','Permanent record IDs started on this computer.',0);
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
INSERT INTO "core__sync_state" VALUES('household_id','0e75eea9-942d-43fe-9375-d93b39774b29','2026-12-24T20:08:12+00:00');
INSERT INTO "core__sync_state" VALUES('exchange_schema','1','2026-12-24T20:08:12+00:00');
INSERT INTO "core__sync_state" VALUES('epoch','1','2026-12-24T20:08:12+00:00');
CREATE TABLE core__sync_tables (
    table_name TEXT PRIMARY KEY,
    since TEXT NOT NULL
);
INSERT INTO "core__sync_tables" VALUES('people__people','2026-12-24T20:08:11+00:00');
INSERT INTO "core__sync_tables" VALUES('people__roles','2026-12-24T20:08:11+00:00');
INSERT INTO "core__sync_tables" VALUES('people__important_info','2026-12-24T20:08:11+00:00');
INSERT INTO "core__sync_tables" VALUES('stock__places','2026-12-24T20:08:12+00:00');
INSERT INTO "core__sync_tables" VALUES('stock__items','2026-12-24T20:08:12+00:00');
INSERT INTO "core__sync_tables" VALUES('stock__lots','2026-12-24T20:08:12+00:00');
INSERT INTO "core__sync_tables" VALUES('stock__movements','2026-12-24T20:08:12+00:00');
INSERT INTO "core__sync_tables" VALUES('stock__refunds','2026-12-24T20:08:12+00:00');
INSERT INTO "core__sync_tables" VALUES('stock__connections','2026-12-24T20:08:12+00:00');
INSERT INTO "core__sync_tables" VALUES('vehicles__vehicles','2026-12-24T20:08:12+00:00');
INSERT INTO "core__sync_tables" VALUES('vehicles__insurance','2026-12-24T20:08:12+00:00');
INSERT INTO "core__sync_tables" VALUES('vehicles__services','2026-12-24T20:08:12+00:00');
INSERT INTO "core__sync_tables" VALUES('bills_insurance__commitments','2026-12-24T20:08:12+00:00');
INSERT INTO "core__sync_tables" VALUES('collections__collections','2026-12-24T20:08:12+00:00');
INSERT INTO "core__sync_tables" VALUES('collections__items','2026-12-24T20:08:12+00:00');
INSERT INTO "core__sync_tables" VALUES('documents__documents','2026-12-24T20:08:12+00:00');
INSERT INTO "core__sync_tables" VALUES('documents__copy_places','2026-12-24T20:08:12+00:00');
INSERT INTO "core__sync_tables" VALUES('garden__beds','2026-12-24T20:08:12+00:00');
INSERT INTO "core__sync_tables" VALUES('garden__crops','2026-12-24T20:08:12+00:00');
INSERT INTO "core__sync_tables" VALUES('garden__plantings','2026-12-24T20:08:12+00:00');
INSERT INTO "core__sync_tables" VALUES('garden__harvests','2026-12-24T20:08:12+00:00');
INSERT INTO "core__sync_tables" VALUES('garden__jobs','2026-12-24T20:08:12+00:00');
INSERT INTO "core__sync_tables" VALUES('grab_list__things','2026-12-24T20:08:12+00:00');
INSERT INTO "core__sync_tables" VALUES('home_care__jobs','2026-12-24T20:08:12+00:00');
INSERT INTO "core__sync_tables" VALUES('home_care__work_done','2026-12-24T20:08:12+00:00');
INSERT INTO "core__sync_tables" VALUES('home_inventory__belongings','2026-12-24T20:08:12+00:00');
INSERT INTO "core__sync_tables" VALUES('home_layout__exits','2026-12-24T20:08:12+00:00');
INSERT INTO "core__sync_tables" VALUES('home_layout__shutoffs','2026-12-24T20:08:12+00:00');
INSERT INTO "core__sync_tables" VALUES('home_layout__equipment','2026-12-24T20:08:12+00:00');
INSERT INTO "core__sync_tables" VALUES('home_layout__meters','2026-12-24T20:08:12+00:00');
INSERT INTO "core__sync_tables" VALUES('lent_out__loans','2026-12-24T20:08:12+00:00');
INSERT INTO "core__sync_tables" VALUES('medical__kits','2026-12-24T20:08:12+00:00');
INSERT INTO "core__sync_tables" VALUES('medical__kit_checks','2026-12-24T20:08:12+00:00');
INSERT INTO "core__sync_tables" VALUES('medical__training','2026-12-24T20:08:12+00:00');
INSERT INTO "core__sync_tables" VALUES('medicine_doses__doses','2026-12-24T20:08:12+00:00');
INSERT INTO "core__sync_tables" VALUES('medicine_plan__plans','2026-12-24T20:08:12+00:00');
INSERT INTO "core__sync_tables" VALUES('money__accounts','2026-12-24T20:08:12+00:00');
INSERT INTO "core__sync_tables" VALUES('money__transactions','2026-12-24T20:08:12+00:00');
INSERT INTO "core__sync_tables" VALUES('money__transfers','2026-12-24T20:08:12+00:00');
INSERT INTO "core__sync_tables" VALUES('money__categories','2026-12-24T20:08:12+00:00');
INSERT INTO "core__sync_tables" VALUES('money__tags','2026-12-24T20:08:12+00:00');
INSERT INTO "core__sync_tables" VALUES('money__bank_layouts','2026-12-24T20:08:12+00:00');
INSERT INTO "core__sync_tables" VALUES('money__budgets','2026-12-24T20:08:12+00:00');
INSERT INTO "core__sync_tables" VALUES('money__money_back','2026-12-24T20:08:12+00:00');
INSERT INTO "core__sync_tables" VALUES('person_visits__visits','2026-12-24T20:08:12+00:00');
INSERT INTO "core__sync_tables" VALUES('pets__pets','2026-12-24T20:08:12+00:00');
INSERT INTO "core__sync_tables" VALUES('pets__treatments','2026-12-24T20:08:12+00:00');
INSERT INTO "core__sync_tables" VALUES('pets__given','2026-12-24T20:08:12+00:00');
INSERT INTO "core__sync_tables" VALUES('pets__weigh_ins','2026-12-24T20:08:12+00:00');
INSERT INTO "core__sync_tables" VALUES('pets__chart_notes','2026-12-24T20:08:12+00:00');
INSERT INTO "core__sync_tables" VALUES('pets__vet_visits','2026-12-24T20:08:12+00:00');
INSERT INTO "core__sync_tables" VALUES('pet_feeding__servings','2026-12-24T20:08:12+00:00');
INSERT INTO "core__sync_tables" VALUES('pet_feeding__complete_weeks','2026-12-24T20:08:12+00:00');
INSERT INTO "core__sync_tables" VALUES('pet_feeding__compare_notes','2026-12-24T20:08:12+00:00');
INSERT INTO "core__sync_tables" VALUES('pet_feeding__stock_foods','2026-12-24T20:08:12+00:00');
INSERT INTO "core__sync_tables" VALUES('readiness__answers','2026-12-24T20:08:12+00:00');
INSERT INTO "core__sync_tables" VALUES('readiness__drill_runs','2026-12-24T20:08:12+00:00');
INSERT INTO "core__sync_tables" VALUES('readiness__drill_steps','2026-12-24T20:08:12+00:00');
INSERT INTO "core__sync_tables" VALUES('routines__routines','2026-12-24T20:08:12+00:00');
INSERT INTO "core__sync_tables" VALUES('routines__times','2026-12-24T20:08:12+00:00');
INSERT INTO "core__sync_tables" VALUES('site_capabilities__capabilities','2026-12-24T20:08:12+00:00');
INSERT INTO "core__sync_tables" VALUES('site_capabilities__scenarios','2026-12-24T20:08:12+00:00');
INSERT INTO "core__sync_tables" VALUES('site_capabilities__needs','2026-12-24T20:08:12+00:00');
INSERT INTO "core__sync_tables" VALUES('site_capabilities__supports','2026-12-24T20:08:12+00:00');
INSERT INTO "core__sync_tables" VALUES('site_capabilities__dependencies','2026-12-24T20:08:12+00:00');
INSERT INTO "core__sync_tables" VALUES('site_capabilities__demands','2026-12-24T20:08:12+00:00');
INSERT INTO "core__sync_tables" VALUES('site_capabilities__resupplies','2026-12-24T20:08:12+00:00');
INSERT INTO "core__sync_tables" VALUES('site_capabilities__followups','2026-12-24T20:08:12+00:00');
INSERT INTO "core__sync_tables" VALUES('utilities__services','2026-12-24T20:08:12+00:00');
INSERT INTO "core__sync_tables" VALUES('vehicle_running__readings','2026-12-24T20:08:12+00:00');
INSERT INTO "core__sync_tables" VALUES('vehicle_running__estimates','2026-12-24T20:08:12+00:00');
INSERT INTO "core__sync_tables" VALUES('vehicle_running__fuel','2026-12-24T20:08:12+00:00');
INSERT INTO "core__sync_tables" VALUES('vehicle_running__complete_months','2026-12-24T20:08:12+00:00');
INSERT INTO "core__sync_tables" VALUES('vehicle_running__chart_notes','2026-12-24T20:08:12+00:00');
INSERT INTO "core__sync_tables" VALUES('wine__wines','2026-12-24T20:08:12+00:00');
INSERT INTO "core__sync_tables" VALUES('wine__bottles','2026-12-24T20:08:12+00:00');
INSERT INTO "core__sync_tables" VALUES('wine__tastings','2026-12-24T20:08:12+00:00');
INSERT INTO "core__sync_tables" VALUES('wins__wins','2026-12-24T20:08:12+00:00');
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
INSERT INTO "documents__documents" VALUES(1,'2026-12-24T20:08:12+00:00','2026-12-24T20:08:12+00:00','confirmed','person',NULL,0,NULL,'Tenancy agreement','property',1,6,NULL,NULL,'1ad672e9-b8d5-4bd9-8d0e-94d6a1736384',1);
INSERT INTO "documents__documents" VALUES(2,'2026-12-24T20:08:12+00:00','2026-12-24T20:08:12+00:00','confirmed','person',NULL,0,NULL,'Bicycle warranty','warranty',1,NULL,'2027-04-23',NULL,'0c2d6ac1-b65e-469d-b90e-8b22931627eb',1);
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
INSERT INTO "garden__beds" VALUES(1,'2026-12-24T20:08:12+00:00','2026-12-24T20:08:12+00:00','confirmed','person',NULL,0,NULL,'Kitchen windowsill pot',8,NULL,'aef7720a-9495-4c6a-903d-d2de10120193',1);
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
INSERT INTO "garden__crops" VALUES(1,'2026-12-24T20:08:12+00:00','2026-12-24T20:08:12+00:00','confirmed','person',NULL,0,NULL,'Parsley','Example leaf',NULL,'aeb7f105-df94-4b30-9e4e-ae3cec96897d',1);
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
INSERT INTO "garden__harvests" VALUES(1,'2026-12-24T20:08:12+00:00','2026-12-24T20:08:12+00:00','confirmed','person',NULL,0,NULL,1,'2026-12-22',1.0,'bunches',NULL,'1dc98020-c176-4a82-9f96-96ef90797c85',1);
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
INSERT INTO "garden__jobs" VALUES(1,'2026-12-24T20:08:12+00:00','2026-12-24T20:08:12+00:00','confirmed','person',NULL,0,NULL,'Check windowsill pot',1,'2026-12-30',0,NULL,NULL,'712e377e-56ae-46ca-a24e-3a1df675939e',1);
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
INSERT INTO "garden__plantings" VALUES(1,'2026-12-24T20:08:12+00:00','2026-12-24T20:08:12+00:00','confirmed','person',NULL,0,NULL,'Windowsill parsley 2026',1,1,'2026-11-19',1,NULL,'d033c207-cbfc-4bcb-9c66-1d756df78374',1);
CREATE TABLE grab_list__things (
    id INTEGER PRIMARY KEY,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    review_status TEXT NOT NULL DEFAULT 'confirmed',
    source TEXT NOT NULL DEFAULT 'person',
    batch_id INTEGER,
    edited_by_person INTEGER NOT NULL DEFAULT 0,
    deleted_at TEXT,
    name TEXT,
    priority TEXT,
    rank INTEGER,
    place INTEGER REFERENCES stock__places(id) ON DELETE SET NULL,
    private_place TEXT,
    item INTEGER REFERENCES stock__items(id) ON DELETE SET NULL,
    document INTEGER,
    carrier INTEGER REFERENCES people__people(id) ON DELETE SET NULL,
    notes TEXT
, global_id TEXT, row_revision INTEGER NOT NULL DEFAULT 0);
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
INSERT INTO "home_care__jobs" VALUES(1,'2026-12-24T20:08:12+00:00','2026-12-24T20:08:12+00:00','confirmed','person',NULL,0,NULL,'Boiler service','heating_cooling',6,5,NULL,'2027-02-02','The letting agent books the engineer and sends the date.',NULL,NULL,'647b1eae-c13f-4da8-89e0-c844655b03bd',1);
INSERT INTO "home_care__jobs" VALUES(2,'2026-12-24T20:08:12+00:00','2026-12-24T20:08:12+00:00','confirmed','person',NULL,0,NULL,'Bleed the radiators','heating_cooling',NULL,1,NULL,NULL,NULL,NULL,NULL,'ad52fbd6-489e-4944-b03a-46b576857ca2',1);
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
CREATE TABLE home_inventory__belongings (
    id INTEGER PRIMARY KEY,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    review_status TEXT NOT NULL DEFAULT 'confirmed',
    source TEXT NOT NULL DEFAULT 'person',
    batch_id INTEGER,
    edited_by_person INTEGER NOT NULL DEFAULT 0,
    deleted_at TEXT,
    name TEXT,
    room INTEGER REFERENCES stock__places(id) ON DELETE RESTRICT,
    quantity INTEGER,
    make_model TEXT,
    serial TEXT,
    bought_on TEXT,
    paid INTEGER,
    receipt_kept TEXT,
    photos_kept TEXT,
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
INSERT INTO "home_layout__exits" VALUES(1,'2026-12-24T20:08:12+00:00','2026-12-24T20:08:12+00:00','confirmed','person',NULL,0,NULL,'Flat door','Second floor',2,'Out of the flat door and down the shared stairs to the street door.',NULL,NULL,NULL,'d1404c95-548a-45f5-ba55-3f668a91bb68',1);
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
INSERT INTO "home_layout__meters" VALUES(1,'2026-12-24T20:08:12+00:00','2026-12-24T20:08:12+00:00','confirmed','person',NULL,0,NULL,'Flat water meter','water',4,'Inside the kitchen cupboard.',NULL,NULL,'7ff1d61f-2c2c-47ef-9ea1-b3c2a3b8a3d7',1);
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
INSERT INTO "lent_out__loans" VALUES(1,'2026-12-24T20:08:12+00:00','2026-12-24T20:08:12+00:00','confirmed','person',NULL,0,NULL,'Spare bike pump',NULL,2,'2026-12-04','2026-12-22','out',NULL,NULL,'47423122-342f-45d0-8566-abcb46e07ad9',1);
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
INSERT INTO "medical__kit_checks" VALUES(1,'2026-12-24T20:08:12+00:00','2026-12-24T20:08:12+00:00','confirmed','person',NULL,0,NULL,1,'2026-12-04',NULL,1,'Checked supplies; next check date not chosen yet.','8e9c6a12-17c1-4d49-adfc-3e3993e58b31',1);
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
INSERT INTO "medical__kits" VALUES(1,'2026-12-24T20:08:12+00:00','2026-12-24T20:08:12+00:00','confirmed','person',NULL,0,NULL,'Small first aid kit',4,'2026-12-04',NULL,NULL,'home','269b0eaf-c95e-4174-84b5-16cc44c61e63',1);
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
CREATE TABLE medicine_plan__plans (
    id INTEGER PRIMARY KEY,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    review_status TEXT NOT NULL DEFAULT 'confirmed',
    source TEXT NOT NULL DEFAULT 'person',
    batch_id INTEGER,
    edited_by_person INTEGER NOT NULL DEFAULT 0,
    deleted_at TEXT,
    person INTEGER REFERENCES people__people(id) ON DELETE RESTRICT,
    medication INTEGER REFERENCES people__important_info(id) ON DELETE RESTRICT,
    times TEXT,
    days TEXT,
    starts TEXT,
    ends TEXT,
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
CREATE TABLE money__budgets (
    id INTEGER PRIMARY KEY,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    review_status TEXT NOT NULL DEFAULT 'confirmed',
    source TEXT NOT NULL DEFAULT 'person',
    batch_id INTEGER,
    edited_by_person INTEGER NOT NULL DEFAULT 0,
    deleted_at TEXT,
    scope TEXT,
    currency TEXT,
    amount INTEGER,
    starts_on TEXT,
    ends_on TEXT,
    carry TEXT,
    notes TEXT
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
CREATE TABLE money__money_back (
    id INTEGER PRIMARY KEY,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    review_status TEXT NOT NULL DEFAULT 'confirmed',
    source TEXT NOT NULL DEFAULT 'person',
    batch_id INTEGER,
    edited_by_person INTEGER NOT NULL DEFAULT 0,
    deleted_at TEXT,
    money_in INTEGER REFERENCES money__transactions(id) ON DELETE RESTRICT,
    money_out INTEGER REFERENCES money__transactions(id) ON DELETE RESTRICT,
    stock_refund INTEGER,
    more_than_paid INTEGER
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
, vehicle INTEGER, global_id TEXT, row_revision INTEGER NOT NULL DEFAULT 0);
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
INSERT INTO "people__important_info" VALUES(1,'2026-12-24T20:08:12+00:00','2026-12-24T20:08:12+00:00','confirmed','person',NULL,0,NULL,1,'dietary','Coeliac disease: strictly gluten free.','0c207f98-c4ff-40f9-989e-2da8e1559272',0);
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
INSERT INTO "people__people" VALUES(1,'2026-12-24T20:08:12+00:00','2026-12-24T20:08:12+00:00','confirmed','person',NULL,1,NULL,'Sam Taylor',1,'other','07700 900123',NULL,'sam.taylor@example.com',NULL,'1993-07-25','Works at Initech. In the office on Tuesdays and Thursdays, at home otherwise.','6dee9fe3-5ff4-435b-90d2-e42a36551e20',2);
INSERT INTO "people__people" VALUES(2,'2026-12-24T20:08:12+00:00','2026-12-24T20:08:12+00:00','confirmed','person',NULL,0,NULL,'Chris Taylor',0,'family',NULL,NULL,NULL,'Leeds',NULL,'Sam''s brother. Number still to add.','ab6939f0-3cfc-4903-a771-903c6c1433ea',1);
INSERT INTO "people__people" VALUES(3,'2026-12-24T20:08:12+00:00','2026-12-24T20:08:12+00:00','confirmed','person',NULL,0,NULL,'Priya Shah',0,'friend','07700 900456',NULL,'priya.shah@example.com',NULL,NULL,'Lives two streets away. Has a spare key.','9540a88f-5f7c-49d1-8868-3fe5e31f40fa',1);
INSERT INTO "people__people" VALUES(4,'2026-12-24T20:08:12+00:00','2026-12-24T20:08:12+00:00','confirmed','person',NULL,0,NULL,'Mr Okafor',0,'neighbour','020 7946 0123',NULL,NULL,'Flat 4, downstairs',NULL,NULL,'6f8557a3-8da6-401c-a8a3-5856f9329f57',1);
INSERT INTO "people__people" VALUES(5,'2026-12-24T20:08:12+00:00','2026-12-24T20:08:12+00:00','confirmed','person',NULL,0,NULL,'Northgate Lettings',0,'professional','0161 496 0000',NULL,NULL,NULL,NULL,'Landlord''s agent. Emergency repairs line, day or night.','cc595e04-aa7f-4921-b3f7-cbb62df9059d',1);
INSERT INTO "people__people" VALUES(6,'2026-12-24T20:08:12+00:00','2026-12-24T20:08:12+00:00','confirmed','person',NULL,0,NULL,'Initech',0,'professional','0161 496 0500',NULL,NULL,NULL,NULL,'Sam''s work.','9410437b-2db5-4b5b-8e9e-f21075c11103',1);
INSERT INTO "people__people" VALUES(7,'2026-12-24T20:08:12+00:00','2026-12-24T20:08:12+00:00','confirmed','person',NULL,0,NULL,'Example Water UK',0,NULL,'07700 900790',NULL,NULL,NULL,NULL,NULL,'1d067653-f9b4-40b0-b752-34595c3d6e91',1);
INSERT INTO "people__people" VALUES(8,'2026-12-24T20:08:12+00:00','2026-12-24T20:08:12+00:00','confirmed','person',NULL,0,NULL,'Example Water Faults UK',0,NULL,'07700 900791',NULL,NULL,NULL,NULL,NULL,'7008a689-09e3-49e5-b05a-6a36b2acd3f6',1);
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
INSERT INTO "people__roles" VALUES(1,'2026-12-24T20:08:12+00:00','2026-12-24T20:08:12+00:00','confirmed','person',NULL,0,NULL,2,'emergency_contact',1,NULL,'deea6cfe-4f7c-4e5b-9747-2dc3a82ab23e',1);
INSERT INTO "people__roles" VALUES(2,'2026-12-24T20:08:12+00:00','2026-12-24T20:08:12+00:00','confirmed','person',NULL,0,NULL,3,'key_holder',2,NULL,'10f2ba2b-e925-4d72-91c1-f5998b31ed1a',1);
INSERT INTO "people__roles" VALUES(3,'2026-12-24T20:08:12+00:00','2026-12-24T20:08:12+00:00','confirmed','person',NULL,0,NULL,4,'neighbour',3,NULL,'3c92ba16-ddea-4076-8093-8248d9e2d7b0',1);
INSERT INTO "people__roles" VALUES(4,'2026-12-24T20:08:12+00:00','2026-12-24T20:08:12+00:00','confirmed','person',NULL,0,NULL,5,'other',4,'Landlord: leaks, heating, broken locks.','836faf3f-2199-452b-9523-4389b74c39a2',1);
INSERT INTO "people__roles" VALUES(5,'2026-12-24T20:08:12+00:00','2026-12-24T20:08:12+00:00','confirmed','person',NULL,0,NULL,6,'workplace',5,NULL,'0f7b23bc-1a7d-4a25-a747-6191236f79c7',1);
CREATE TABLE person_visits__visits (
    id INTEGER PRIMARY KEY,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    review_status TEXT NOT NULL DEFAULT 'confirmed',
    source TEXT NOT NULL DEFAULT 'person',
    batch_id INTEGER,
    edited_by_person INTEGER NOT NULL DEFAULT 0,
    deleted_at TEXT,
    person INTEGER REFERENCES people__people(id) ON DELETE RESTRICT,
    day TEXT,
    kind TEXT,
    seen_by INTEGER REFERENCES people__people(id) ON DELETE SET NULL,
    reason TEXT,
    follow_up TEXT,
    notes TEXT
, global_id TEXT, row_revision INTEGER NOT NULL DEFAULT 0);
CREATE TABLE pet_feeding__compare_notes (
    id INTEGER PRIMARY KEY,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    review_status TEXT NOT NULL DEFAULT 'confirmed',
    source TEXT NOT NULL DEFAULT 'person',
    batch_id INTEGER,
    edited_by_person INTEGER NOT NULL DEFAULT 0,
    deleted_at TEXT,
    pet INTEGER REFERENCES pets__pets(id) ON DELETE CASCADE,
    answered_on TEXT,
    answer TEXT,
    note TEXT,
    from_week TEXT,
    to_week TEXT,
    noticed TEXT
, global_id TEXT, row_revision INTEGER NOT NULL DEFAULT 0);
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
, stock_out INTEGER, global_id TEXT, row_revision INTEGER NOT NULL DEFAULT 0);
CREATE TABLE pet_feeding__stock_foods (
    id INTEGER PRIMARY KEY,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    review_status TEXT NOT NULL DEFAULT 'confirmed',
    source TEXT NOT NULL DEFAULT 'person',
    batch_id INTEGER,
    edited_by_person INTEGER NOT NULL DEFAULT 0,
    deleted_at TEXT,
    food TEXT,
    item INTEGER,
    notes TEXT
, global_id TEXT, row_revision INTEGER NOT NULL DEFAULT 0);
CREATE TABLE pets__chart_notes (
    id INTEGER PRIMARY KEY,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    review_status TEXT NOT NULL DEFAULT 'confirmed',
    source TEXT NOT NULL DEFAULT 'person',
    batch_id INTEGER,
    edited_by_person INTEGER NOT NULL DEFAULT 0,
    deleted_at TEXT,
    pet INTEGER REFERENCES pets__pets(id) ON DELETE CASCADE,
    from_day TEXT,
    to_day TEXT,
    note TEXT
, leave_out INTEGER, global_id TEXT, row_revision INTEGER NOT NULL DEFAULT 0);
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
, weight_below REAL, weight_above REAL, weight_watch_unit TEXT, weight_watch_stopped TEXT, global_id TEXT, row_revision INTEGER NOT NULL DEFAULT 0);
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
, unit TEXT, global_id TEXT, row_revision INTEGER NOT NULL DEFAULT 0);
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
INSERT INTO "readiness__answers" VALUES(1,'2026-12-24T20:08:12+00:00','2026-12-24T20:08:12+00:00','confirmed','person',NULL,0,NULL,'storm-storm-alerts','not_yet','2026-12-24','2027-01-23','Choose a local warning source.',NULL,NULL,'d1fb5569-c815-4e29-aff2-c6ee17b96422',1);
INSERT INTO "readiness__answers" VALUES(2,'2026-12-24T20:08:12+00:00','2026-12-24T20:08:12+00:00','confirmed','person',NULL,0,NULL,'leaving-contact-away','not_yet','2026-12-20','2027-01-19','Chris is the contact, but his phone number still needs adding.',NULL,NULL,'4303f076-513b-4ad9-bf6c-f4844ef55492',1);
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
INSERT INTO "readiness__drill_runs" VALUES(1,'2026-12-24T20:08:12+00:00','2026-12-24T20:08:12+00:00','confirmed','person',NULL,0,NULL,'bedroom-fire-night',1,'2026-12-23','2026-12-23','2027-12-23','practised','3b2335f1-3a88-41cd-a67f-d1f92d5cbf69',1);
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
INSERT INTO "routines__routines" VALUES(1,'2026-12-24T20:08:12+00:00','2026-12-24T20:08:12+00:00','confirmed','person',NULL,0,NULL,'Water the windowsill herbs',8,NULL,3,'days','2026-12-25','2026-12-25',NULL,0,NULL,'43275182-d253-4ee0-9394-09883c9cdf7c',1);
INSERT INTO "routines__routines" VALUES(2,'2026-12-24T20:08:12+00:00','2026-12-24T20:08:12+00:00','confirmed','person',NULL,0,NULL,'Defrost the freezer',1,NULL,NULL,NULL,NULL,NULL,NULL,0,NULL,'a02bc709-da3a-40e9-8a9b-ce5df93037fe',1);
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
CREATE TABLE site_capabilities__capabilities (
    id INTEGER PRIMARY KEY,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    review_status TEXT NOT NULL DEFAULT 'confirmed',
    source TEXT NOT NULL DEFAULT 'person',
    batch_id INTEGER,
    edited_by_person INTEGER NOT NULL DEFAULT 0,
    deleted_at TEXT,
    name TEXT,
    purpose TEXT,
    importance TEXT,
    place INTEGER,
    state TEXT,
    assessed_on TEXT,
    assessed_by INTEGER,
    notes TEXT
, global_id TEXT, row_revision INTEGER NOT NULL DEFAULT 0);
CREATE TABLE site_capabilities__demands (
    id INTEGER PRIMARY KEY,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    review_status TEXT NOT NULL DEFAULT 'confirmed',
    source TEXT NOT NULL DEFAULT 'person',
    batch_id INTEGER,
    edited_by_person INTEGER NOT NULL DEFAULT 0,
    deleted_at TEXT,
    scenario INTEGER REFERENCES site_capabilities__scenarios(id) ON DELETE RESTRICT,
    capability INTEGER REFERENCES site_capabilities__capabilities(id) ON DELETE RESTRICT,
    amount_per_day REAL,
    unit TEXT,
    reserve REAL,
    notes TEXT
, global_id TEXT, row_revision INTEGER NOT NULL DEFAULT 0);
CREATE TABLE site_capabilities__dependencies (
    id INTEGER PRIMARY KEY,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    review_status TEXT NOT NULL DEFAULT 'confirmed',
    source TEXT NOT NULL DEFAULT 'person',
    batch_id INTEGER,
    edited_by_person INTEGER NOT NULL DEFAULT 0,
    deleted_at TEXT,
    capability INTEGER REFERENCES site_capabilities__capabilities(id) ON DELETE RESTRICT,
    depends_on INTEGER REFERENCES site_capabilities__capabilities(id) ON DELETE RESTRICT,
    notes TEXT
, global_id TEXT, row_revision INTEGER NOT NULL DEFAULT 0);
CREATE TABLE site_capabilities__followups (
    id INTEGER PRIMARY KEY,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    review_status TEXT NOT NULL DEFAULT 'confirmed',
    source TEXT NOT NULL DEFAULT 'person',
    batch_id INTEGER,
    edited_by_person INTEGER NOT NULL DEFAULT 0,
    deleted_at TEXT,
    scenario INTEGER REFERENCES site_capabilities__scenarios(id) ON DELETE SET NULL,
    capability INTEGER REFERENCES site_capabilities__capabilities(id) ON DELETE SET NULL,
    what TEXT,
    owner INTEGER,
    due_on TEXT,
    status TEXT,
    done_on TEXT,
    notes TEXT
, global_id TEXT, row_revision INTEGER NOT NULL DEFAULT 0);
CREATE TABLE site_capabilities__needs (
    id INTEGER PRIMARY KEY,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    review_status TEXT NOT NULL DEFAULT 'confirmed',
    source TEXT NOT NULL DEFAULT 'person',
    batch_id INTEGER,
    edited_by_person INTEGER NOT NULL DEFAULT 0,
    deleted_at TEXT,
    scenario INTEGER REFERENCES site_capabilities__scenarios(id) ON DELETE RESTRICT,
    capability INTEGER REFERENCES site_capabilities__capabilities(id) ON DELETE RESTRICT,
    priority TEXT,
    notes TEXT
, global_id TEXT, row_revision INTEGER NOT NULL DEFAULT 0);
CREATE TABLE site_capabilities__resupplies (
    id INTEGER PRIMARY KEY,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    review_status TEXT NOT NULL DEFAULT 'confirmed',
    source TEXT NOT NULL DEFAULT 'person',
    batch_id INTEGER,
    edited_by_person INTEGER NOT NULL DEFAULT 0,
    deleted_at TEXT,
    name TEXT,
    item INTEGER,
    provider INTEGER,
    lead_days INTEGER,
    owner INTEGER,
    order_state TEXT,
    expected_on TEXT,
    notes TEXT
, global_id TEXT, row_revision INTEGER NOT NULL DEFAULT 0);
CREATE TABLE site_capabilities__scenarios (
    id INTEGER PRIMARY KEY,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    review_status TEXT NOT NULL DEFAULT 'confirmed',
    source TEXT NOT NULL DEFAULT 'person',
    batch_id INTEGER,
    edited_by_person INTEGER NOT NULL DEFAULT 0,
    deleted_at TEXT,
    name TEXT,
    duration_days INTEGER,
    owner INTEGER,
    notes TEXT
, global_id TEXT, row_revision INTEGER NOT NULL DEFAULT 0);
CREATE TABLE site_capabilities__supports (
    id INTEGER PRIMARY KEY,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    review_status TEXT NOT NULL DEFAULT 'confirmed',
    source TEXT NOT NULL DEFAULT 'person',
    batch_id INTEGER,
    edited_by_person INTEGER NOT NULL DEFAULT 0,
    deleted_at TEXT,
    name TEXT,
    capability INTEGER REFERENCES site_capabilities__capabilities(id) ON DELETE RESTRICT,
    item INTEGER,
    role TEXT,
    observed TEXT,
    checked_on TEXT,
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
INSERT INTO "stock__connections" VALUES(1,'2026-12-24T20:08:12+00:00','2026-12-24T20:08:12+00:00','confirmed','person',NULL,0,NULL,2,1,'door',NULL,NULL,'3fe1850b-160a-4292-80f8-ee3e35dbc0f8',1);
INSERT INTO "stock__connections" VALUES(2,'2026-12-24T20:08:12+00:00','2026-12-24T20:08:12+00:00','confirmed','person',NULL,0,NULL,2,3,'outside_door','Front door.',NULL,'91d0979a-0453-4d70-95ca-183bc6b12b7b',1);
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
INSERT INTO "stock__items" VALUES(1,'2026-12-24T20:08:12+00:00','2026-12-24T20:08:12+00:00','confirmed','person',NULL,0,NULL,'Bottled water (6 x 2 L)','water',12.0,'litres',9.0,NULL,'2027-08-21',NULL,1,'8736c06e-adeb-4e72-8112-df991e5951ef',2);
INSERT INTO "stock__items" VALUES(2,'2026-12-24T20:08:12+00:00','2026-12-24T20:08:12+00:00','confirmed','person',NULL,0,NULL,'Distilled water (for the iron)','water',1.0,'litres',NULL,NULL,NULL,'For the steam iron. Not for drinking.',0,'a2e5370c-1d62-4173-b538-1ef21b8650a9',1);
INSERT INTO "stock__items" VALUES(3,'2026-12-24T20:08:12+00:00','2026-12-24T20:08:12+00:00','confirmed','person',NULL,0,NULL,'Gluten-free pasta','pantry',2.0,'packs',2.0,NULL,'2027-06-22',NULL,NULL,'a8d761f8-45ae-4aa6-9a16-7c83d1f20edf',1);
INSERT INTO "stock__items" VALUES(4,'2026-12-24T20:08:12+00:00','2026-12-24T20:08:12+00:00','confirmed','person',NULL,0,NULL,'Tinned soup','pantry',3.0,'tins',4.0,NULL,'2027-11-09',NULL,NULL,'94a75fa5-8191-47dd-a196-7cfc19e0f6ed',2);
INSERT INTO "stock__items" VALUES(5,'2026-12-24T20:08:12+00:00','2026-12-24T20:08:12+00:00','confirmed','person',NULL,0,NULL,'Oat milk','pantry',2.0,'cartons',1.0,NULL,'2026-12-30',NULL,NULL,'f6c45857-a8aa-4b32-96c0-f97d1ec4c4b2',2);
INSERT INTO "stock__items" VALUES(6,'2026-12-24T20:08:12+00:00','2026-12-24T20:08:12+00:00','confirmed','person',NULL,0,NULL,'Paracetamol','first_aid',1.0,'packs',1.0,NULL,'2027-05-23',NULL,NULL,'ce161a0f-6e91-40cb-a734-b3688bc6c9c0',1);
INSERT INTO "stock__items" VALUES(7,'2026-12-24T20:08:12+00:00','2026-12-24T20:08:12+00:00','confirmed','person',NULL,0,NULL,'Plasters','first_aid',20.0,'plasters',NULL,NULL,NULL,NULL,NULL,'78127e59-f751-4b8d-be4e-a6872c5ab586',1);
INSERT INTO "stock__items" VALUES(8,'2026-12-24T20:08:12+00:00','2026-12-24T20:08:12+00:00','confirmed','person',NULL,0,NULL,'Torch','power',1.0,'torches',1.0,NULL,NULL,NULL,NULL,'ad7ef2a8-8345-44a4-afc1-1210709a507a',1);
INSERT INTO "stock__items" VALUES(9,'2026-12-24T20:08:12+00:00','2026-12-24T20:08:12+00:00','confirmed','person',NULL,0,NULL,'AA batteries','power',2.0,'batteries',4.0,NULL,NULL,NULL,NULL,'70529f9e-46f4-4b5e-a14a-421e3974f684',1);
INSERT INTO "stock__items" VALUES(10,'2026-12-24T20:08:12+00:00','2026-12-24T20:08:12+00:00','confirmed','person',NULL,0,NULL,'Washing-up liquid','cleaning',1.0,'bottles',1.0,NULL,NULL,NULL,NULL,'3e41d6dd-af16-4ed2-b9b5-a60f52380d4b',1);
INSERT INTO "stock__items" VALUES(11,'2026-12-24T20:08:12+00:00','2026-12-24T20:08:12+00:00','confirmed','person',NULL,0,NULL,'Bike inner tube','other',1.0,'tubes',1.0,NULL,NULL,NULL,NULL,'ccbdbde3-aa13-4a99-9f34-25286fc11b70',1);
INSERT INTO "stock__items" VALUES(12,'2026-12-24T20:08:12+00:00','2026-12-24T20:08:12+00:00','confirmed','person',NULL,0,NULL,'Picture hooks','hardware',1.0,'packs',NULL,NULL,NULL,NULL,NULL,'7fc2ef42-17ef-4e9a-b769-89f221950f55',1);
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
, unit TEXT, global_id TEXT, row_revision INTEGER NOT NULL DEFAULT 0);
INSERT INTO "stock__lots" VALUES(1,'2026-12-24T20:08:12+00:00','2026-12-24T20:08:12+00:00','confirmed','person',NULL,1,NULL,1,12.0,'2027-08-21',6,NULL,'litres','278a68b8-e709-443f-806f-4ae828bb1e0e',2);
INSERT INTO "stock__lots" VALUES(2,'2026-12-24T20:08:12+00:00','2026-12-24T20:08:12+00:00','confirmed','person',NULL,0,NULL,2,1.0,NULL,5,NULL,'litres','b2a91a79-8aa5-4719-8461-0eae5ab91819',1);
INSERT INTO "stock__lots" VALUES(3,'2026-12-24T20:08:12+00:00','2026-12-24T20:08:12+00:00','confirmed','person',NULL,0,NULL,3,2.0,'2027-06-22',4,NULL,'packs','092fe168-c722-4bce-bd1a-58224935242e',1);
INSERT INTO "stock__lots" VALUES(4,'2026-12-24T20:08:12+00:00','2026-12-24T20:08:12+00:00','confirmed','person',NULL,1,NULL,4,3.0,'2027-11-09',4,NULL,'tins','93cafd21-eb88-4630-8efc-0fb4ff6c881c',2);
INSERT INTO "stock__lots" VALUES(5,'2026-12-24T20:08:12+00:00','2026-12-24T20:08:12+00:00','confirmed','person',NULL,1,NULL,5,2.0,'2026-12-30',4,NULL,'cartons','cb0c7709-73f1-4684-b3d6-cd1dd261a35b',2);
INSERT INTO "stock__lots" VALUES(6,'2026-12-24T20:08:12+00:00','2026-12-24T20:08:12+00:00','confirmed','person',NULL,0,NULL,6,1.0,'2027-05-23',4,NULL,'packs','e46ece64-5ab1-4c83-8859-f7f97424ac0d',1);
INSERT INTO "stock__lots" VALUES(7,'2026-12-24T20:08:12+00:00','2026-12-24T20:08:12+00:00','confirmed','person',NULL,0,NULL,7,20.0,NULL,4,NULL,'plasters','8d8a6eab-918a-4ae6-bf9e-f5b32b1b0ba2',1);
INSERT INTO "stock__lots" VALUES(8,'2026-12-24T20:08:12+00:00','2026-12-24T20:08:12+00:00','confirmed','person',NULL,0,NULL,8,1.0,NULL,6,NULL,'torches','1ae494fd-125f-4483-a027-07e4f885e776',1);
INSERT INTO "stock__lots" VALUES(9,'2026-12-24T20:08:12+00:00','2026-12-24T20:08:12+00:00','confirmed','person',NULL,0,NULL,9,2.0,NULL,6,NULL,'batteries','c7474d5c-c046-431e-9f24-6f1cfac1084f',1);
INSERT INTO "stock__lots" VALUES(10,'2026-12-24T20:08:12+00:00','2026-12-24T20:08:12+00:00','confirmed','person',NULL,0,NULL,10,1.0,NULL,5,NULL,'bottles','24dc2121-5f7c-429b-a2f2-d2c1b605e8fb',1);
INSERT INTO "stock__lots" VALUES(11,'2026-12-24T20:08:12+00:00','2026-12-24T20:08:12+00:00','confirmed','person',NULL,0,NULL,11,1.0,NULL,7,NULL,'tubes','a3ce91cf-201d-4f71-8331-2258e8048601',1);
INSERT INTO "stock__lots" VALUES(12,'2026-12-24T20:08:12+00:00','2026-12-24T20:08:12+00:00','confirmed','person',NULL,0,NULL,12,1.0,NULL,6,NULL,'packs','7568ced9-7876-48fb-8add-7cb4b026b760',1);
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
, lot INTEGER REFERENCES stock__lots(id) ON DELETE SET NULL, expires TEXT, place INTEGER REFERENCES stock__places(id) ON DELETE SET NULL, price INTEGER, price_basis TEXT, paid_total INTEGER, currency TEXT, unit TEXT, global_id TEXT, row_revision INTEGER NOT NULL DEFAULT 0);
INSERT INTO "stock__movements" VALUES(1,'2026-12-24T20:08:12+00:00','2026-12-24T20:08:12+00:00','confirmed','person',NULL,0,NULL,1,'bought',12.0,'2026-12-16','After the storm warning on the news.',1,NULL,NULL,NULL,NULL,NULL,NULL,'litres','1c207e53-1b83-48aa-81f9-01aacf1830d7',1);
INSERT INTO "stock__movements" VALUES(2,'2026-12-24T20:08:12+00:00','2026-12-24T20:08:12+00:00','confirmed','person',NULL,0,NULL,4,'used',1.0,'2026-12-21',NULL,4,NULL,NULL,NULL,NULL,NULL,NULL,'tins','de53a506-a431-4c54-b2c8-a494694f6365',1);
INSERT INTO "stock__movements" VALUES(3,'2026-12-24T20:08:12+00:00','2026-12-24T20:08:12+00:00','confirmed','person',NULL,0,NULL,5,'bought',2.0,'2026-12-23',NULL,5,NULL,NULL,165,'each',330,'GBP','cartons','7ce455c5-12c1-411e-89c0-f9f2634cb97e',1);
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
INSERT INTO "stock__places" VALUES(1,'2026-12-24T20:08:12+00:00','2026-12-24T20:08:12+00:00','confirmed','person',NULL,0,NULL,'Kitchen',NULL,NULL,NULL,NULL,NULL,'a384652e-2ed2-4b52-a1e0-28a18b298401',1);
INSERT INTO "stock__places" VALUES(2,'2026-12-24T20:08:12+00:00','2026-12-24T20:08:12+00:00','confirmed','person',NULL,0,NULL,'Hall',NULL,NULL,NULL,NULL,NULL,'3702a0e0-4aa9-4c0b-9ae2-e6badb9d6d10',1);
INSERT INTO "stock__places" VALUES(3,'2026-12-24T20:08:12+00:00','2026-12-24T20:08:12+00:00','confirmed','person',NULL,0,NULL,'Outside',NULL,NULL,NULL,NULL,NULL,'f267c8a1-fa7b-45fd-87f1-24a47bf4d8ae',1);
INSERT INTO "stock__places" VALUES(4,'2026-12-24T20:08:12+00:00','2026-12-24T20:08:12+00:00','confirmed','person',NULL,0,NULL,'Kitchen cupboard',NULL,1,NULL,NULL,NULL,'73b41f75-ffb8-4637-be33-20c56e24da78',1);
INSERT INTO "stock__places" VALUES(5,'2026-12-24T20:08:12+00:00','2026-12-24T20:08:12+00:00','confirmed','person',NULL,0,NULL,'Under the sink',NULL,1,NULL,NULL,NULL,'01418f01-045d-43d3-81dc-8786aa5ff92a',1);
INSERT INTO "stock__places" VALUES(6,'2026-12-24T20:08:12+00:00','2026-12-24T20:08:12+00:00','confirmed','person',NULL,0,NULL,'Hall cupboard','Next to the boiler.',2,NULL,NULL,NULL,'a8b05f2c-1236-4dd4-8508-5cb2e053ee35',1);
INSERT INTO "stock__places" VALUES(7,'2026-12-24T20:08:12+00:00','2026-12-24T20:08:12+00:00','confirmed','person',NULL,0,NULL,'Bike shed',NULL,3,NULL,NULL,NULL,'212bb59f-1965-4a41-a6ea-c0bb17c63eeb',1);
INSERT INTO "stock__places" VALUES(8,'2026-12-24T20:08:12+00:00','2026-12-24T20:08:12+00:00','confirmed','person',NULL,0,NULL,'Windowsill',NULL,1,NULL,NULL,NULL,'2ae77708-4b76-4ef8-a442-531463ca8e4a',1);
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
INSERT INTO "utilities__services" VALUES(1,'2026-12-24T20:08:12+00:00','2026-12-24T20:08:12+00:00','confirmed','person',NULL,0,NULL,'Flat water','water',7,8,NULL,1,NULL,'••••0103','71eb866c-61c7-4076-9a9b-42f6beef5e36',1);
CREATE TABLE vehicle_running__chart_notes (
    id INTEGER PRIMARY KEY,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    review_status TEXT NOT NULL DEFAULT 'confirmed',
    source TEXT NOT NULL DEFAULT 'person',
    batch_id INTEGER,
    edited_by_person INTEGER NOT NULL DEFAULT 0,
    deleted_at TEXT,
    vehicle INTEGER REFERENCES vehicles__vehicles(id) ON DELETE CASCADE,
    from_day TEXT,
    to_day TEXT,
    note TEXT
, leave_out INTEGER, global_id TEXT, row_revision INTEGER NOT NULL DEFAULT 0);
CREATE TABLE vehicle_running__complete_months (
    id INTEGER PRIMARY KEY,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    review_status TEXT NOT NULL DEFAULT 'confirmed',
    source TEXT NOT NULL DEFAULT 'person',
    batch_id INTEGER,
    edited_by_person INTEGER NOT NULL DEFAULT 0,
    deleted_at TEXT,
    vehicle INTEGER REFERENCES vehicles__vehicles(id) ON DELETE CASCADE,
    month_of TEXT
, global_id TEXT, row_revision INTEGER NOT NULL DEFAULT 0);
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
INSERT INTO "vehicle_running__estimates" VALUES(1,'2026-12-24T20:08:12+00:00','2026-12-24T20:08:12+00:00','confirmed','person',NULL,0,NULL,1,'other',NULL,'2026-12-20',5500,NULL,NULL,NULL,'57cc4ab6-22ad-46a5-9cc6-220d8da6b58a',1);
CREATE TABLE vehicle_running__fuel (
    id INTEGER PRIMARY KEY,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    review_status TEXT NOT NULL DEFAULT 'confirmed',
    source TEXT NOT NULL DEFAULT 'person',
    batch_id INTEGER,
    edited_by_person INTEGER NOT NULL DEFAULT 0,
    deleted_at TEXT,
    vehicle INTEGER REFERENCES vehicles__vehicles(id) ON DELETE RESTRICT,
    filled_at TEXT,
    amount REAL,
    unit TEXT,
    notes TEXT
, global_id TEXT, row_revision INTEGER NOT NULL DEFAULT 0);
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
INSERT INTO "vehicle_running__readings" VALUES(1,'2026-12-24T20:08:12+00:00','2026-12-24T20:08:12+00:00','confirmed','person',NULL,0,NULL,1,'2026-12-23T17:00:00',70200,'mi',NULL,'a5976b0a-c617-482a-b654-59bc59ea621b',1);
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
INSERT INTO "vehicles__services" VALUES(1,'2026-12-24T20:08:12+00:00','2026-12-24T20:08:12+00:00','confirmed','person',NULL,0,NULL,1,'MOT test','2026-01-13','2027-01-13',NULL,'4661206b-ca08-4ced-8fa9-dd15806c5685',1);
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
INSERT INTO "vehicles__vehicles" VALUES(1,'2026-12-24T20:08:12+00:00','2026-12-24T20:08:12+00:00','confirmed','person',NULL,0,NULL,'Small car',NULL,'2027-04-13',NULL,NULL,NULL,'Parked on the street outside the flats.','6bddc19c-4e88-4034-8300-9c19b43c0776',1);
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
INSERT INTO "wine__bottles" VALUES(1,'2026-12-24T20:08:12+00:00','2026-12-24T20:08:12+00:00','confirmed','person',NULL,0,NULL,1,1,'Kitchen cupboard','2026-12-16',NULL,'485ced25-b206-4347-9125-c4f051b76980',1);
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
INSERT INTO "wine__tastings" VALUES(1,'2026-12-24T20:08:12+00:00','2026-12-24T20:08:12+00:00','confirmed','person',NULL,0,NULL,1,'2026-12-21','Light and easy to remember.','84869d79-a7e7-45f5-81a4-c8cb5d4fc26f',1);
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
INSERT INTO "wine__wines" VALUES(1,'2026-12-24T20:08:12+00:00','2026-12-24T20:08:12+00:00','confirmed','person',NULL,0,NULL,'Weekend Rosé','Example Vineyard',2024,'Fictional Valley','Rosé blend','961928bd-5b30-4581-93b3-1701a0ec5e07',1);
CREATE TABLE wins__wins (
    id INTEGER PRIMARY KEY,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    review_status TEXT NOT NULL DEFAULT 'confirmed',
    source TEXT NOT NULL DEFAULT 'person',
    batch_id INTEGER,
    edited_by_person INTEGER NOT NULL DEFAULT 0,
    deleted_at TEXT,
    day TEXT,
    kind TEXT,
    what TEXT,
    records TEXT,
    amount REAL,
    unit TEXT,
    notes TEXT
, global_id TEXT, row_revision INTEGER NOT NULL DEFAULT 0);
CREATE INDEX core__audit__record__idx ON core__audit(table_name, record_id);
CREATE INDEX core__audit__at__idx ON core__audit(at);
CREATE INDEX core__helper_batches__helper__idx ON core__helper_batches(helper_id, created_at);
CREATE INDEX core__sync_changes__record__idx ON core__sync_changes(table_name, global_id);
CREATE INDEX core__helper_allowances__helper_day__idx ON core__helper_allowances(helper_id, day);
CREATE INDEX core__reminder_moves__target__idx ON core__reminder_moves(target_table, target_id);
CREATE INDEX core__proposals__status__idx ON core__proposals(status, batch_id);
CREATE INDEX core__shopping_lines__open ON core__shopping_lines (sent_batch, removed_at);
CREATE INDEX core__complete_through__measure ON core__complete_through (measure, taken_back_at);
CREATE INDEX core__seasonal_ticks__season ON core__seasonal_ticks (season, item, undone_at);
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
CREATE INDEX collections__items__collection__idx ON collections__items(collection);
CREATE INDEX collections__items__place__idx ON collections__items(place);
CREATE INDEX collections__items__sold_on__idx ON collections__items(sold_on);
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
CREATE INDEX grab_list__things__place__idx ON grab_list__things(place);
CREATE INDEX grab_list__things__item__idx ON grab_list__things(item);
CREATE INDEX grab_list__things__document__idx ON grab_list__things(document);
CREATE INDEX grab_list__things__carrier__idx ON grab_list__things(carrier);
CREATE INDEX home_care__jobs__place__idx ON home_care__jobs(place);
CREATE INDEX home_care__jobs__who_does_it__idx ON home_care__jobs(who_does_it);
CREATE INDEX home_care__jobs__last_done__idx ON home_care__jobs(last_done);
CREATE INDEX home_care__jobs__next_due__idx ON home_care__jobs(next_due);
CREATE INDEX home_care__work_done__job__idx ON home_care__work_done(job);
CREATE INDEX home_care__work_done__done_on__idx ON home_care__work_done(done_on);
CREATE INDEX home_care__work_done__done_by__idx ON home_care__work_done(done_by);
CREATE INDEX home_inventory__belongings__room__idx ON home_inventory__belongings(room);
CREATE INDEX home_inventory__belongings__bought_on__idx ON home_inventory__belongings(bought_on);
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
CREATE INDEX medicine_plan__plans__person__idx ON medicine_plan__plans(person);
CREATE INDEX medicine_plan__plans__medication__idx ON medicine_plan__plans(medication);
CREATE INDEX medicine_plan__plans__starts__idx ON medicine_plan__plans(starts);
CREATE INDEX medicine_plan__plans__ends__idx ON medicine_plan__plans(ends);
CREATE INDEX money__accounts__starting_on__idx ON money__accounts(starting_on);
CREATE INDEX money__transactions__happened_on__idx ON money__transactions(happened_on);
CREATE INDEX money__transactions__account__idx ON money__transactions(account);
CREATE INDEX money__transfers__happened_on__idx ON money__transfers(happened_on);
CREATE INDEX money__transfers__from_account__idx ON money__transfers(from_account);
CREATE INDEX money__transfers__to_account__idx ON money__transfers(to_account);
CREATE INDEX money__bank_layouts__account__idx ON money__bank_layouts(account);
CREATE INDEX money__budgets__starts_on__idx ON money__budgets(starts_on);
CREATE INDEX money__budgets__ends_on__idx ON money__budgets(ends_on);
CREATE INDEX money__money_back__money_in__idx ON money__money_back(money_in);
CREATE INDEX money__money_back__money_out__idx ON money__money_back(money_out);
CREATE INDEX money__money_back__stock_refund__idx ON money__money_back(stock_refund);
CREATE UNIQUE INDEX money__money_back__one_money_in ON money__money_back(money_in) WHERE deleted_at IS NULL;
CREATE UNIQUE INDEX money__money_back__one_stock_refund ON money__money_back(stock_refund)
    WHERE deleted_at IS NULL AND stock_refund IS NOT NULL;
CREATE INDEX money__transactions__vehicle__idx ON money__transactions(vehicle);
CREATE INDEX person_visits__visits__person__idx ON person_visits__visits(person);
CREATE INDEX person_visits__visits__day__idx ON person_visits__visits(day);
CREATE INDEX person_visits__visits__seen_by__idx ON person_visits__visits(seen_by);
CREATE INDEX person_visits__visits__follow_up__idx ON person_visits__visits(follow_up);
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
CREATE INDEX pets__chart_notes__pet__idx ON pets__chart_notes(pet);
CREATE INDEX pets__chart_notes__from_day__idx ON pets__chart_notes(from_day);
CREATE INDEX pets__chart_notes__to_day__idx ON pets__chart_notes(to_day);
CREATE INDEX pet_feeding__servings__pet__idx ON pet_feeding__servings(pet);
CREATE INDEX pet_feeding__servings__given_at__idx ON pet_feeding__servings(given_at);
CREATE INDEX pet_feeding__complete_weeks__pet__idx ON pet_feeding__complete_weeks(pet);
CREATE INDEX pet_feeding__complete_weeks__week_of__idx ON pet_feeding__complete_weeks(week_of);
CREATE INDEX pet_feeding__compare_notes__pet__idx ON pet_feeding__compare_notes(pet);
CREATE INDEX pet_feeding__compare_notes__answered_on__idx ON pet_feeding__compare_notes(answered_on);
CREATE INDEX pet_feeding__compare_notes__from_week__idx ON pet_feeding__compare_notes(from_week);
CREATE INDEX pet_feeding__compare_notes__to_week__idx ON pet_feeding__compare_notes(to_week);
CREATE INDEX pet_feeding__servings__stock_out__idx ON pet_feeding__servings(stock_out);
CREATE INDEX pet_feeding__stock_foods__item__idx ON pet_feeding__stock_foods(item);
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
CREATE INDEX site_capabilities__capabilities__place__idx ON site_capabilities__capabilities(place);
CREATE INDEX site_capabilities__capabilities__assessed_on__idx ON site_capabilities__capabilities(assessed_on);
CREATE INDEX site_capabilities__capabilities__assessed_by__idx ON site_capabilities__capabilities(assessed_by);
CREATE INDEX site_capabilities__scenarios__owner__idx ON site_capabilities__scenarios(owner);
CREATE INDEX site_capabilities__needs__scenario__idx ON site_capabilities__needs(scenario);
CREATE INDEX site_capabilities__needs__capability__idx ON site_capabilities__needs(capability);
CREATE INDEX site_capabilities__supports__capability__idx ON site_capabilities__supports(capability);
CREATE INDEX site_capabilities__supports__item__idx ON site_capabilities__supports(item);
CREATE INDEX site_capabilities__supports__checked_on__idx ON site_capabilities__supports(checked_on);
CREATE INDEX site_capabilities__dependencies__capability__idx ON site_capabilities__dependencies(capability);
CREATE INDEX site_capabilities__dependencies__depends_on__idx ON site_capabilities__dependencies(depends_on);
CREATE INDEX site_capabilities__demands__scenario__idx ON site_capabilities__demands(scenario);
CREATE INDEX site_capabilities__demands__capability__idx ON site_capabilities__demands(capability);
CREATE INDEX site_capabilities__resupplies__item__idx ON site_capabilities__resupplies(item);
CREATE INDEX site_capabilities__resupplies__provider__idx ON site_capabilities__resupplies(provider);
CREATE INDEX site_capabilities__resupplies__owner__idx ON site_capabilities__resupplies(owner);
CREATE INDEX site_capabilities__resupplies__expected_on__idx ON site_capabilities__resupplies(expected_on);
CREATE INDEX site_capabilities__followups__scenario__idx ON site_capabilities__followups(scenario);
CREATE INDEX site_capabilities__followups__capability__idx ON site_capabilities__followups(capability);
CREATE INDEX site_capabilities__followups__owner__idx ON site_capabilities__followups(owner);
CREATE INDEX site_capabilities__followups__due_on__idx ON site_capabilities__followups(due_on);
CREATE INDEX site_capabilities__followups__done_on__idx ON site_capabilities__followups(done_on);
CREATE INDEX utilities__services__provider__idx ON utilities__services(provider);
CREATE INDEX utilities__services__fault_contact__idx ON utilities__services(fault_contact);
CREATE INDEX utilities__services__meter__idx ON utilities__services(meter);
CREATE INDEX vehicle_running__readings__vehicle__idx ON vehicle_running__readings(vehicle);
CREATE INDEX vehicle_running__readings__read_at__idx ON vehicle_running__readings(read_at);
CREATE INDEX vehicle_running__estimates__service__idx ON vehicle_running__estimates(service);
CREATE INDEX vehicle_running__estimates__provider__idx ON vehicle_running__estimates(provider);
CREATE INDEX vehicle_running__estimates__quoted_on__idx ON vehicle_running__estimates(quoted_on);
CREATE INDEX vehicle_running__estimates__good_until__idx ON vehicle_running__estimates(good_until);
CREATE INDEX vehicle_running__fuel__vehicle__idx ON vehicle_running__fuel(vehicle);
CREATE INDEX vehicle_running__fuel__filled_at__idx ON vehicle_running__fuel(filled_at);
CREATE INDEX vehicle_running__complete_months__vehicle__idx ON vehicle_running__complete_months(vehicle);
CREATE INDEX vehicle_running__complete_months__month_of__idx ON vehicle_running__complete_months(month_of);
CREATE INDEX vehicle_running__chart_notes__vehicle__idx ON vehicle_running__chart_notes(vehicle);
CREATE INDEX vehicle_running__chart_notes__from_day__idx ON vehicle_running__chart_notes(from_day);
CREATE INDEX vehicle_running__chart_notes__to_day__idx ON vehicle_running__chart_notes(to_day);
CREATE INDEX wine__bottles__wine__idx ON wine__bottles(wine);
CREATE INDEX wine__bottles__bought_on__idx ON wine__bottles(bought_on);
CREATE INDEX wine__tastings__wine__idx ON wine__tastings(wine);
CREATE INDEX wine__tastings__tasted_on__idx ON wine__tastings(tasted_on);
CREATE INDEX wins__wins__day__idx ON wins__wins(day);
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
CREATE UNIQUE INDEX collections__collections__global_id__idx ON collections__collections(global_id);
CREATE UNIQUE INDEX collections__items__global_id__idx ON collections__items(global_id);
CREATE UNIQUE INDEX documents__documents__global_id__idx ON documents__documents(global_id);
CREATE UNIQUE INDEX documents__copy_places__global_id__idx ON documents__copy_places(global_id);
CREATE UNIQUE INDEX garden__beds__global_id__idx ON garden__beds(global_id);
CREATE UNIQUE INDEX garden__crops__global_id__idx ON garden__crops(global_id);
CREATE UNIQUE INDEX garden__plantings__global_id__idx ON garden__plantings(global_id);
CREATE UNIQUE INDEX garden__harvests__global_id__idx ON garden__harvests(global_id);
CREATE UNIQUE INDEX garden__jobs__global_id__idx ON garden__jobs(global_id);
CREATE UNIQUE INDEX grab_list__things__global_id__idx ON grab_list__things(global_id);
CREATE UNIQUE INDEX home_care__jobs__global_id__idx ON home_care__jobs(global_id);
CREATE UNIQUE INDEX home_care__work_done__global_id__idx ON home_care__work_done(global_id);
CREATE UNIQUE INDEX home_inventory__belongings__global_id__idx ON home_inventory__belongings(global_id);
CREATE UNIQUE INDEX home_layout__exits__global_id__idx ON home_layout__exits(global_id);
CREATE UNIQUE INDEX home_layout__shutoffs__global_id__idx ON home_layout__shutoffs(global_id);
CREATE UNIQUE INDEX home_layout__equipment__global_id__idx ON home_layout__equipment(global_id);
CREATE UNIQUE INDEX home_layout__meters__global_id__idx ON home_layout__meters(global_id);
CREATE UNIQUE INDEX lent_out__loans__global_id__idx ON lent_out__loans(global_id);
CREATE UNIQUE INDEX medical__kits__global_id__idx ON medical__kits(global_id);
CREATE UNIQUE INDEX medical__kit_checks__global_id__idx ON medical__kit_checks(global_id);
CREATE UNIQUE INDEX medical__training__global_id__idx ON medical__training(global_id);
CREATE UNIQUE INDEX medicine_doses__doses__global_id__idx ON medicine_doses__doses(global_id);
CREATE UNIQUE INDEX medicine_plan__plans__global_id__idx ON medicine_plan__plans(global_id);
CREATE UNIQUE INDEX money__accounts__global_id__idx ON money__accounts(global_id);
CREATE UNIQUE INDEX money__transactions__global_id__idx ON money__transactions(global_id);
CREATE UNIQUE INDEX money__transfers__global_id__idx ON money__transfers(global_id);
CREATE UNIQUE INDEX money__categories__global_id__idx ON money__categories(global_id);
CREATE UNIQUE INDEX money__tags__global_id__idx ON money__tags(global_id);
CREATE UNIQUE INDEX money__bank_layouts__global_id__idx ON money__bank_layouts(global_id);
CREATE UNIQUE INDEX money__budgets__global_id__idx ON money__budgets(global_id);
CREATE UNIQUE INDEX money__money_back__global_id__idx ON money__money_back(global_id);
CREATE UNIQUE INDEX person_visits__visits__global_id__idx ON person_visits__visits(global_id);
CREATE UNIQUE INDEX pets__pets__global_id__idx ON pets__pets(global_id);
CREATE UNIQUE INDEX pets__treatments__global_id__idx ON pets__treatments(global_id);
CREATE UNIQUE INDEX pets__given__global_id__idx ON pets__given(global_id);
CREATE UNIQUE INDEX pets__weigh_ins__global_id__idx ON pets__weigh_ins(global_id);
CREATE UNIQUE INDEX pets__chart_notes__global_id__idx ON pets__chart_notes(global_id);
CREATE UNIQUE INDEX pets__vet_visits__global_id__idx ON pets__vet_visits(global_id);
CREATE UNIQUE INDEX pet_feeding__servings__global_id__idx ON pet_feeding__servings(global_id);
CREATE UNIQUE INDEX pet_feeding__complete_weeks__global_id__idx ON pet_feeding__complete_weeks(global_id);
CREATE UNIQUE INDEX pet_feeding__compare_notes__global_id__idx ON pet_feeding__compare_notes(global_id);
CREATE UNIQUE INDEX pet_feeding__stock_foods__global_id__idx ON pet_feeding__stock_foods(global_id);
CREATE UNIQUE INDEX readiness__answers__global_id__idx ON readiness__answers(global_id);
CREATE UNIQUE INDEX readiness__drill_runs__global_id__idx ON readiness__drill_runs(global_id);
CREATE UNIQUE INDEX readiness__drill_steps__global_id__idx ON readiness__drill_steps(global_id);
CREATE UNIQUE INDEX routines__routines__global_id__idx ON routines__routines(global_id);
CREATE UNIQUE INDEX routines__times__global_id__idx ON routines__times(global_id);
CREATE UNIQUE INDEX site_capabilities__capabilities__global_id__idx ON site_capabilities__capabilities(global_id);
CREATE UNIQUE INDEX site_capabilities__scenarios__global_id__idx ON site_capabilities__scenarios(global_id);
CREATE UNIQUE INDEX site_capabilities__needs__global_id__idx ON site_capabilities__needs(global_id);
CREATE UNIQUE INDEX site_capabilities__supports__global_id__idx ON site_capabilities__supports(global_id);
CREATE UNIQUE INDEX site_capabilities__dependencies__global_id__idx ON site_capabilities__dependencies(global_id);
CREATE UNIQUE INDEX site_capabilities__demands__global_id__idx ON site_capabilities__demands(global_id);
CREATE UNIQUE INDEX site_capabilities__resupplies__global_id__idx ON site_capabilities__resupplies(global_id);
CREATE UNIQUE INDEX site_capabilities__followups__global_id__idx ON site_capabilities__followups(global_id);
CREATE UNIQUE INDEX utilities__services__global_id__idx ON utilities__services(global_id);
CREATE UNIQUE INDEX vehicle_running__readings__global_id__idx ON vehicle_running__readings(global_id);
CREATE UNIQUE INDEX vehicle_running__estimates__global_id__idx ON vehicle_running__estimates(global_id);
CREATE UNIQUE INDEX vehicle_running__fuel__global_id__idx ON vehicle_running__fuel(global_id);
CREATE UNIQUE INDEX vehicle_running__complete_months__global_id__idx ON vehicle_running__complete_months(global_id);
CREATE UNIQUE INDEX vehicle_running__chart_notes__global_id__idx ON vehicle_running__chart_notes(global_id);
CREATE UNIQUE INDEX wine__wines__global_id__idx ON wine__wines(global_id);
CREATE UNIQUE INDEX wine__bottles__global_id__idx ON wine__bottles(global_id);
CREATE UNIQUE INDEX wine__tastings__global_id__idx ON wine__tastings(global_id);
CREATE UNIQUE INDEX wins__wins__global_id__idx ON wins__wins(global_id);
DELETE FROM "sqlite_sequence";
INSERT INTO "sqlite_sequence" VALUES('core__sync_changes',85);
COMMIT;
PRAGMA user_version = 19;
