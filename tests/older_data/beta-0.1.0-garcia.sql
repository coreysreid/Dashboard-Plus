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
, reference_last4 TEXT, set_aside_from TEXT, global_id TEXT, row_revision INTEGER NOT NULL DEFAULT 0);
INSERT INTO "bills_insurance__commitments" VALUES(1,'2026-12-24T20:08:16+00:00','2026-12-24T20:08:16+00:00','confirmed','person',NULL,0,NULL,'Contents insurance','policy','contents',NULL,21000,'yearly','2027-02-04','Broad example contents description; check the policy for limits',NULL,NULL,NULL,NULL,'••••5528',NULL,'be61f6c6-277a-4c4b-8bee-8e2aa2ac9cdd',0);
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
INSERT INTO "core__audit" VALUES(1,'2026-12-24T20:08:16+00:00','person','create','people__people',1,NULL,'{"lives_here": 1, "name": "Maria Garcia"}',NULL);
INSERT INTO "core__audit" VALUES(2,'2026-12-24T20:08:16+00:00','person','create','people__people',2,NULL,'{"lives_here": 1, "name": "Carlos Garcia"}',NULL);
INSERT INTO "core__audit" VALUES(3,'2026-12-24T20:08:16+00:00','person','create','people__people',3,NULL,'{"lives_here": 1, "name": "Sofia Garcia"}',NULL);
INSERT INTO "core__audit" VALUES(4,'2026-12-24T20:08:16+00:00','person','create','people__people',4,NULL,'{"lives_here": 1, "name": "Rosa Garcia"}',NULL);
INSERT INTO "core__audit" VALUES(5,'2026-12-24T20:08:16+00:00','person','create','pets__pets',1,NULL,'{"name": "Luna", "species": "cat", "weight_watch_unit": "kg"}',NULL);
INSERT INTO "core__audit" VALUES(6,'2026-12-24T20:08:16+00:00','person','user_first_owner','core__users',1,NULL,'{"name": "Me", "people_global_id": null, "role": "owner", "uid": "d4be75dc-d587-4f67-91ea-f51b864a404f"}',NULL);
INSERT INTO "core__audit" VALUES(7,'2026-12-24T20:08:16+00:00','person','update','people__people',1,'{"birthday": null, "email": null, "notes": null, "phone": null, "relationship": null}','{"birthday": "1979-05-30", "email": "maria.garcia@example.com", "notes": "Teacher at Lincoln High School. Rosa''s main carer.", "phone": "(415) 555-0101", "relationship": "partner"}',NULL);
INSERT INTO "core__audit" VALUES(8,'2026-12-24T20:08:16+00:00','person','update','people__people',2,'{"birthday": null, "email": null, "notes": null, "other_phone": null, "phone": null, "relationship": null}','{"birthday": "1977-01-18", "email": "carlos.garcia@example.com", "notes": "Engineer at Globex Corporation, about an hour away by train. The other phone is his desk.", "other_phone": "(415) 555-0161", "phone": "(415) 555-0102", "relationship": "partner"}',NULL);
INSERT INTO "core__audit" VALUES(9,'2026-12-24T20:08:16+00:00','person','update','people__people',3,'{"birthday": null, "notes": null, "phone": null, "relationship": null}','{"birthday": "2010-08-09", "notes": "Grade 10 at Lincoln High School.", "phone": "(415) 555-0103", "relationship": "child"}',NULL);
INSERT INTO "core__audit" VALUES(10,'2026-12-24T20:08:16+00:00','person','update','people__people',4,'{"birthday": null, "notes": null, "phone": null, "relationship": null}','{"birthday": "1948-12-03", "notes": "Maria''s mother. Home most days.", "phone": "(415) 555-0104", "relationship": "parent"}',NULL);
INSERT INTO "core__audit" VALUES(11,'2026-12-24T20:08:16+00:00','person','create','people__people',5,NULL,'{"address": "310 Example Avenue, Oakland", "email": "luis.garcia@example.org", "lives_here": 0, "name": "Luis Garcia", "notes": "Carlos''s brother. Out-of-area contact if local phone lines are busy.", "phone": "(510) 555-0110", "relationship": "family"}',NULL);
INSERT INTO "core__audit" VALUES(12,'2026-12-24T20:08:16+00:00','person','create','people__people',6,NULL,'{"address": "Apartment 3B, across the hall", "lives_here": 0, "name": "Mei Chen", "notes": "Retired nurse. Has a spare key and checks on Rosa.", "phone": "(415) 555-0120", "relationship": "neighbour"}',NULL);
INSERT INTO "core__audit" VALUES(13,'2026-12-24T20:08:16+00:00','person','create','people__people',7,NULL,'{"address": "Bayview Family Clinic, 200 Bay Street", "lives_here": 0, "name": "Dr Priya Patel", "notes": "Rosa''s and the family''s doctor.", "phone": "(415) 555-0130", "relationship": "professional"}',NULL);
INSERT INTO "core__audit" VALUES(14,'2026-12-24T20:08:16+00:00','person','create','people__people',8,NULL,'{"lives_here": 0, "name": "Bayview Pharmacy", "notes": "Rosa''s prescriptions are on auto-refill.", "phone": "(415) 555-0140", "relationship": "professional"}',NULL);
INSERT INTO "core__audit" VALUES(15,'2026-12-24T20:08:16+00:00','person','create','people__people',9,NULL,'{"lives_here": 0, "name": "Dr Kevin Kim", "notes": "Dentist. Sofia''s braces check every six weeks.", "relationship": "professional"}',NULL);
INSERT INTO "core__audit" VALUES(16,'2026-12-24T20:08:16+00:00','person','create','people__people',10,NULL,'{"lives_here": 0, "name": "Whisker Wellness Vet", "notes": "Luna''s vet.", "phone": "(415) 555-0150", "relationship": "professional"}',NULL);
INSERT INTO "core__audit" VALUES(17,'2026-12-24T20:08:16+00:00','person','create','people__people',11,NULL,'{"lives_here": 0, "name": "Globex Corporation", "notes": "Carlos''s work, main reception.", "phone": "(415) 555-0160", "relationship": "professional"}',NULL);
INSERT INTO "core__audit" VALUES(18,'2026-12-24T20:08:16+00:00','person','create','people__people',12,NULL,'{"lives_here": 0, "name": "Lincoln High School", "phone": "(415) 555-0170", "relationship": "professional"}',NULL);
INSERT INTO "core__audit" VALUES(19,'2026-12-24T20:08:16+00:00','person','create','people__people',13,NULL,'{"lives_here": 0, "name": "Building manager", "notes": "Gas and water shut-off for the building. Elevator problems.", "phone": "(415) 555-0180", "relationship": "professional"}',NULL);
INSERT INTO "core__audit" VALUES(20,'2026-12-24T20:08:16+00:00','person','create','people__people',14,NULL,'{"lives_here": 0, "name": "Example Roadside Service", "notes": "Roadside help for the household car.", "phone": "(800) 555-0199", "relationship": "professional"}',NULL);
INSERT INTO "core__audit" VALUES(21,'2026-12-24T20:08:16+00:00','person','create','people__people',15,NULL,'{"lives_here": 0, "name": "Example Power US", "phone": "(415) 555-0111"}',NULL);
INSERT INTO "core__audit" VALUES(22,'2026-12-24T20:08:16+00:00','person','create','people__people',16,NULL,'{"lives_here": 0, "name": "Example Power Faults US", "phone": "(415) 555-0112"}',NULL);
INSERT INTO "core__audit" VALUES(23,'2026-12-24T20:08:16+00:00','person','create','people__roles',1,NULL,'{"person": 14, "priority": 9, "role": "roadside_assistance"}',NULL);
INSERT INTO "core__audit" VALUES(24,'2026-12-24T20:08:16+00:00','person','create','people__roles',2,NULL,'{"notes": "Out of area: easier to reach after an earthquake.", "person": 5, "priority": 1, "role": "emergency_contact"}',NULL);
INSERT INTO "core__audit" VALUES(25,'2026-12-24T20:08:16+00:00','person','create','people__roles',3,NULL,'{"person": 6, "priority": 2, "role": "emergency_contact"}',NULL);
INSERT INTO "core__audit" VALUES(26,'2026-12-24T20:08:16+00:00','person','create','people__roles',4,NULL,'{"person": 6, "priority": 3, "role": "key_holder"}',NULL);
INSERT INTO "core__audit" VALUES(27,'2026-12-24T20:08:16+00:00','person','create','people__roles',5,NULL,'{"person": 7, "priority": 4, "role": "doctor"}',NULL);
INSERT INTO "core__audit" VALUES(28,'2026-12-24T20:08:16+00:00','person','create','people__roles',6,NULL,'{"person": 8, "priority": 5, "role": "pharmacist"}',NULL);
INSERT INTO "core__audit" VALUES(29,'2026-12-24T20:08:16+00:00','person','create','people__roles',7,NULL,'{"notes": "Building manager", "person": 13, "priority": 6, "role": "other"}',NULL);
INSERT INTO "core__audit" VALUES(30,'2026-12-24T20:08:16+00:00','person','create','people__roles',8,NULL,'{"person": 10, "priority": 7, "role": "vet"}',NULL);
INSERT INTO "core__audit" VALUES(31,'2026-12-24T20:08:16+00:00','person','create','people__roles',9,NULL,'{"person": 12, "priority": 8, "role": "school"}',NULL);
INSERT INTO "core__audit" VALUES(32,'2026-12-24T20:08:16+00:00','person','create','people__roles',10,NULL,'{"person": 11, "priority": 9, "role": "workplace"}',NULL);
INSERT INTO "core__audit" VALUES(33,'2026-12-24T20:08:16+00:00','person','create','people__roles',11,NULL,'{"person": 9, "priority": 10, "role": "dentist"}',NULL);
INSERT INTO "core__audit" VALUES(34,'2026-12-24T20:08:16+00:00','person','create','people__important_info',1,NULL,'{"detail": "Uses a walker and cannot manage the stairs quickly. Needs someone with her to leave the building; the elevator stops in a power cut.", "kind": "care_need", "person": 4}',NULL);
INSERT INTO "core__audit" VALUES(35,'2026-12-24T20:08:16+00:00','person','create','people__important_info',2,NULL,'{"detail": "Type 2 diabetes. High blood pressure.", "kind": "condition", "person": 4}',NULL);
INSERT INTO "core__audit" VALUES(36,'2026-12-24T20:08:16+00:00','person','create','people__important_info',3,NULL,'{"detail": "Metformin 500 mg twice a day with meals; lisinopril 10 mg each morning. Pill organiser on the kitchen counter.", "kind": "medication", "person": 4}',NULL);
INSERT INTO "core__audit" VALUES(37,'2026-12-24T20:08:16+00:00','person','create','people__important_info',4,NULL,'{"detail": "Penicillin: rash and swelling.", "kind": "allergy", "person": 3}',NULL);
INSERT INTO "core__audit" VALUES(38,'2026-12-24T20:08:16+00:00','person','create','people__important_info',5,NULL,'{"detail": "Vegetarian.", "kind": "dietary", "person": 2}',NULL);
INSERT INTO "core__audit" VALUES(39,'2026-12-24T20:08:16+00:00','person','create','people__important_info',6,NULL,'{"detail": "Spare apartment key. Ask the building manager for the front door code.", "kind": "access", "person": 6}',NULL);
INSERT INTO "core__audit" VALUES(40,'2026-12-24T20:08:16+00:00','person','create','medicine_doses__doses',1,NULL,'{"amount": 1.0, "given_at": "2026-12-23T08:00:00", "given_by": 1, "medication": 3, "recipient": 4, "unit": "tablet"}',NULL);
INSERT INTO "core__audit" VALUES(41,'2026-12-24T20:08:16+00:00','person','create','medicine_doses__doses',2,NULL,'{"given_at": "2026-12-23T18:30:00", "medication": 3, "recipient": 4}',NULL);
INSERT INTO "core__audit" VALUES(42,'2026-12-24T20:08:16+00:00','person','create','person_visits__visits',1,NULL,'{"day": "2026-11-24", "follow_up": "2027-05-23", "kind": "gp", "notes": "Ask about the next appointment date.", "person": 4, "reason": "Routine check-up", "seen_by": 7}',NULL);
INSERT INTO "core__audit" VALUES(43,'2026-12-24T20:08:16+00:00','person','create','person_visits__visits',2,NULL,'{"day": "2026-12-18", "kind": "optometrist", "person": 4, "reason": "Routine appointment"}',NULL);
INSERT INTO "core__audit" VALUES(44,'2026-12-24T20:08:16+00:00','person','update','pets__pets',1,'{"birthday": null, "breed": null, "microchip": null, "notes": null, "owner": null, "vaccinations_due": null, "vet": null}','{"birthday": "2018-02-14", "breed": "Siamese mix", "microchip": "985000000777888", "notes": "Carrier is in the hall closet with the go-bags. Needs her kidney diet food.", "owner": 3, "vaccinations_due": "2026-12-19", "vet": 10}',NULL);
INSERT INTO "core__audit" VALUES(45,'2026-12-24T20:08:16+00:00','person','create','pets__treatments',1,NULL,'{"dose": "Half a tablet twice a day with food", "every_days": 1, "kind": "medicine", "name": "Kidney support tablets", "next_due": "2026-12-24", "notes": "Prescription from Whisker Wellness Vet; refills take two days.", "pet": 1}',NULL);
INSERT INTO "core__audit" VALUES(46,'2026-12-24T20:08:16+00:00','person','create','pets__treatments',2,NULL,'{"every_days": 30, "kind": "flea", "name": "Flea drops", "next_due": "2027-01-05", "pet": 1}',NULL);
INSERT INTO "core__audit" VALUES(47,'2026-12-24T20:08:16+00:00','person','create','pets__given',1,NULL,'{"given_on": "2026-12-06", "treatment": 2}',NULL);
INSERT INTO "core__audit" VALUES(48,'2026-12-24T20:08:16+00:00','person','create','pets__weigh_ins',1,NULL,'{"day": "2026-09-25", "pet": 1, "unit": "kg", "weight": 4.1}',NULL);
INSERT INTO "core__audit" VALUES(49,'2026-12-24T20:08:16+00:00','person','create','pets__weigh_ins',2,NULL,'{"day": "2026-11-24", "notes": "Losing a little weight. Vet to recheck.", "pet": 1, "unit": "kg", "weight": 3.8}',NULL);
INSERT INTO "core__audit" VALUES(50,'2026-12-24T20:08:16+00:00','person','create','pets__vet_visits',1,NULL,'{"cost": 31000, "day": "2026-11-24", "notes": "Early kidney disease. Started tablets and the kidney diet.", "pet": 1, "reason": "Weight loss and drinking more water", "vet": 10}',NULL);
INSERT INTO "core__audit" VALUES(51,'2026-12-24T20:08:16+00:00','person','create','pet_feeding__servings',1,NULL,'{"amount": 1.0, "bowl": "Blue bowl", "food": "Example cat food", "given_at": "2026-12-23T08:00:00", "kind": "bowl", "pet": 1, "unit": "pouch"}',NULL);
INSERT INTO "core__audit" VALUES(52,'2026-12-24T20:08:16+00:00','person','create','pet_feeding__servings',2,NULL,'{"bowl": "Blue bowl", "food": "Example dry cat food", "given_at": "2026-12-23T18:00:00", "kind": "refill", "pet": 1}',NULL);
INSERT INTO "core__audit" VALUES(53,'2026-12-24T20:08:16+00:00','person','create','stock__places',1,NULL,'{"name": "Kitchen"}',NULL);
INSERT INTO "core__audit" VALUES(54,'2026-12-24T20:08:16+00:00','person','create','stock__places',2,NULL,'{"name": "Hallway"}',NULL);
INSERT INTO "core__audit" VALUES(55,'2026-12-24T20:08:16+00:00','person','create','stock__places',3,NULL,'{"name": "Main bedroom"}',NULL);
INSERT INTO "core__audit" VALUES(56,'2026-12-24T20:08:16+00:00','person','create','stock__places',4,NULL,'{"name": "Car"}',NULL);
INSERT INTO "core__audit" VALUES(57,'2026-12-24T20:08:16+00:00','person','create','stock__places',5,NULL,'{"name": "Basement"}',NULL);
INSERT INTO "core__audit" VALUES(58,'2026-12-24T20:08:16+00:00','person','create','stock__places',6,NULL,'{"inside": 1, "name": "Kitchen cabinets"}',NULL);
INSERT INTO "core__audit" VALUES(59,'2026-12-24T20:08:16+00:00','person','create','stock__places',7,NULL,'{"inside": 2, "name": "Hall closet", "notes": "Earthquake go-bags live here, by the front door."}',NULL);
INSERT INTO "core__audit" VALUES(60,'2026-12-24T20:08:16+00:00','person','create','stock__places',8,NULL,'{"inside": 3, "name": "Under the bed", "notes": "Shoes and a flashlight under every bed."}',NULL);
INSERT INTO "core__audit" VALUES(61,'2026-12-24T20:08:16+00:00','person','create','stock__places',9,NULL,'{"name": "Bathroom"}',NULL);
INSERT INTO "core__audit" VALUES(62,'2026-12-24T20:08:16+00:00','person','create','stock__places',10,NULL,'{"inside": 4, "name": "Car trunk"}',NULL);
INSERT INTO "core__audit" VALUES(63,'2026-12-24T20:08:16+00:00','person','create','stock__places',11,NULL,'{"inside": 5, "name": "Storage locker", "notes": "Basement locker 12."}',NULL);
INSERT INTO "core__audit" VALUES(64,'2026-12-24T20:08:16+00:00','person','create','stock__places',12,NULL,'{"name": "Balcony", "notes": "The sunny side, off the kitchen."}',NULL);
INSERT INTO "core__audit" VALUES(65,'2026-12-24T20:08:16+00:00','person','create','stock__connections',1,NULL,'{"kind": "outside_door", "notes": "The apartment door, to the shared stairs.", "place": 2}',NULL);
INSERT INTO "core__audit" VALUES(66,'2026-12-24T20:08:16+00:00','person','create','stock__connections',2,NULL,'{"connects_to": 1, "kind": "opening", "place": 2}',NULL);
INSERT INTO "core__audit" VALUES(67,'2026-12-24T20:08:16+00:00','person','create','stock__connections',3,NULL,'{"connects_to": 3, "kind": "door", "place": 2}',NULL);
INSERT INTO "core__audit" VALUES(68,'2026-12-24T20:08:16+00:00','person','create','stock__connections',4,NULL,'{"connects_to": 9, "kind": "door", "place": 2}',NULL);
INSERT INTO "core__audit" VALUES(69,'2026-12-24T20:08:16+00:00','person','create','stock__connections',5,NULL,'{"connects_to": 12, "kind": "outside_door", "notes": "Sliding door.", "place": 1}',NULL);
INSERT INTO "core__audit" VALUES(70,'2026-12-24T20:08:16+00:00','person','create','stock__items',1,NULL,'{"category": "water", "drinking": 1, "minimum": 30.0, "name": "Water jugs (1 gallon)", "notes": "Six jugs. A gallon is about 3.8 litres.", "unit": "litres"}',NULL);
INSERT INTO "core__audit" VALUES(71,'2026-12-24T20:08:16+00:00','person','create','stock__lots',1,NULL,'{"expires": "2027-04-23", "item": 1, "place": 11, "quantity": 15.1, "unit": "litres"}',NULL);
INSERT INTO "core__audit" VALUES(72,'2026-12-24T20:08:16+00:00','person','update','stock__items',1,'{"expires": null, "quantity": null}','{"expires": "2027-04-23", "quantity": 15.1}',NULL);
INSERT INTO "core__audit" VALUES(73,'2026-12-24T20:08:16+00:00','person','create','stock__items',2,NULL,'{"category": "water", "drinking": 1, "name": "Emergency water pouches", "notes": "In the go-bags.", "unit": "litres"}',NULL);
INSERT INTO "core__audit" VALUES(74,'2026-12-24T20:08:16+00:00','person','create','stock__lots',2,NULL,'{"expires": "2029-06-11", "item": 2, "place": 7, "quantity": 2.0, "unit": "litres"}',NULL);
INSERT INTO "core__audit" VALUES(75,'2026-12-24T20:08:16+00:00','person','update','stock__items',2,'{"expires": null, "quantity": null}','{"expires": "2029-06-11", "quantity": 2.0}',NULL);
INSERT INTO "core__audit" VALUES(76,'2026-12-24T20:08:16+00:00','person','create','stock__items',3,NULL,'{"category": "other", "minimum": 2.0, "name": "Earthquake go-bag", "notes": "Check twice a year: flashlight, radio, whistle, masks, cash, copies of IDs.", "unit": "bags"}',NULL);
INSERT INTO "core__audit" VALUES(77,'2026-12-24T20:08:16+00:00','person','create','stock__lots',3,NULL,'{"item": 3, "place": 7, "quantity": 2.0, "unit": "bags"}',NULL);
INSERT INTO "core__audit" VALUES(78,'2026-12-24T20:08:16+00:00','person','update','stock__items',3,'{"quantity": null}','{"quantity": 2.0}',NULL);
INSERT INTO "core__audit" VALUES(79,'2026-12-24T20:08:16+00:00','person','create','stock__items',4,NULL,'{"category": "pantry", "minimum": 6.0, "name": "Black beans", "unit": "cans"}',NULL);
INSERT INTO "core__audit" VALUES(80,'2026-12-24T20:08:16+00:00','person','create','stock__lots',4,NULL,'{"expires": "2028-06-16", "item": 4, "place": 6, "quantity": 8.0, "unit": "cans"}',NULL);
INSERT INTO "core__audit" VALUES(81,'2026-12-24T20:08:16+00:00','person','update','stock__items',4,'{"expires": null, "quantity": null}','{"expires": "2028-06-16", "quantity": 8.0}',NULL);
INSERT INTO "core__audit" VALUES(82,'2026-12-24T20:08:16+00:00','person','create','stock__items',5,NULL,'{"category": "pantry", "minimum": 2.0, "name": "Rice", "unit": "lb"}',NULL);
INSERT INTO "core__audit" VALUES(83,'2026-12-24T20:08:16+00:00','person','create','stock__lots',5,NULL,'{"expires": "2027-12-24", "item": 5, "place": 6, "quantity": 5.0, "unit": "lb"}',NULL);
INSERT INTO "core__audit" VALUES(84,'2026-12-24T20:08:16+00:00','person','update','stock__items',5,'{"expires": null, "quantity": null}','{"expires": "2027-12-24", "quantity": 5.0}',NULL);
INSERT INTO "core__audit" VALUES(85,'2026-12-24T20:08:16+00:00','person','create','stock__items',6,NULL,'{"category": "pantry", "minimum": 6.0, "name": "Canned soup", "unit": "cans"}',NULL);
INSERT INTO "core__audit" VALUES(86,'2026-12-24T20:08:16+00:00','person','create','stock__lots',6,NULL,'{"expires": "2028-01-28", "item": 6, "place": 6, "quantity": 6.0, "unit": "cans"}',NULL);
INSERT INTO "core__audit" VALUES(87,'2026-12-24T20:08:16+00:00','person','update','stock__items',6,'{"expires": null, "quantity": null}','{"expires": "2028-01-28", "quantity": 6.0}',NULL);
INSERT INTO "core__audit" VALUES(88,'2026-12-24T20:08:16+00:00','person','create','stock__items',7,NULL,'{"category": "pantry", "minimum": 1.0, "name": "Tortillas", "unit": "packs"}',NULL);
INSERT INTO "core__audit" VALUES(89,'2026-12-24T20:08:16+00:00','person','create','stock__lots',7,NULL,'{"expires": "2026-12-28", "item": 7, "place": 6, "quantity": 0.0, "unit": "packs"}',NULL);
INSERT INTO "core__audit" VALUES(90,'2026-12-24T20:08:16+00:00','person','update','stock__items',7,'{"quantity": null}','{"quantity": 0.0}',NULL);
INSERT INTO "core__audit" VALUES(91,'2026-12-24T20:08:16+00:00','person','create','stock__items',8,NULL,'{"category": "pantry", "minimum": 1.0, "name": "Peanut butter", "unit": "jars"}',NULL);
INSERT INTO "core__audit" VALUES(92,'2026-12-24T20:08:16+00:00','person','create','stock__lots',8,NULL,'{"expires": "2027-07-12", "item": 8, "place": 6, "quantity": 2.0, "unit": "jars"}',NULL);
INSERT INTO "core__audit" VALUES(93,'2026-12-24T20:08:16+00:00','person','update','stock__items',8,'{"expires": null, "quantity": null}','{"expires": "2027-07-12", "quantity": 2.0}',NULL);
INSERT INTO "core__audit" VALUES(94,'2026-12-24T20:08:16+00:00','person','create','stock__items',9,NULL,'{"category": "first_aid", "minimum": 30.0, "name": "Prescription tablets (blister packs)", "notes": "Refill at 30.", "unit": "tablets"}',NULL);
INSERT INTO "core__audit" VALUES(95,'2026-12-24T20:08:16+00:00','person','create','stock__lots',9,NULL,'{"expires": "2027-10-20", "item": 9, "place": 6, "quantity": 0.0, "unit": "tablets"}',NULL);
INSERT INTO "core__audit" VALUES(96,'2026-12-24T20:08:16+00:00','person','update','stock__items',9,'{"quantity": null}','{"quantity": 0.0}',NULL);
INSERT INTO "core__audit" VALUES(97,'2026-12-24T20:08:16+00:00','person','create','stock__items',10,NULL,'{"category": "first_aid", "minimum": 14.0, "name": "Lisinopril 10 mg (Rosa)", "unit": "tablets"}',NULL);
INSERT INTO "core__audit" VALUES(98,'2026-12-24T20:08:16+00:00','person','create','stock__lots',10,NULL,'{"expires": "2027-09-30", "item": 10, "place": 6, "quantity": 25.0, "unit": "tablets"}',NULL);
INSERT INTO "core__audit" VALUES(99,'2026-12-24T20:08:16+00:00','person','update','stock__items',10,'{"expires": null, "quantity": null}','{"expires": "2027-09-30", "quantity": 25.0}',NULL);
INSERT INTO "core__audit" VALUES(100,'2026-12-24T20:08:16+00:00','person','create','stock__items',11,NULL,'{"category": "first_aid", "minimum": 50.0, "name": "Blood glucose test strips", "unit": "strips"}',NULL);
INSERT INTO "core__audit" VALUES(101,'2026-12-24T20:08:16+00:00','person','create','stock__lots',11,NULL,'{"expires": "2027-01-11", "item": 11, "place": 9, "quantity": 40.0, "unit": "strips"}',NULL);
INSERT INTO "core__audit" VALUES(102,'2026-12-24T20:08:16+00:00','person','update','stock__items',11,'{"expires": null, "quantity": null}','{"expires": "2027-01-11", "quantity": 40.0}',NULL);
INSERT INTO "core__audit" VALUES(103,'2026-12-24T20:08:16+00:00','person','create','stock__items',12,NULL,'{"category": "first_aid", "minimum": 1.0, "name": "First aid kit", "unit": "kits"}',NULL);
INSERT INTO "core__audit" VALUES(104,'2026-12-24T20:08:16+00:00','person','create','stock__lots',12,NULL,'{"expires": "2028-02-07", "item": 12, "place": 7, "quantity": 1.0, "unit": "kits"}',NULL);
INSERT INTO "core__audit" VALUES(105,'2026-12-24T20:08:16+00:00','person','update','stock__items',12,'{"expires": null, "quantity": null}','{"expires": "2028-02-07", "quantity": 1.0}',NULL);
INSERT INTO "core__audit" VALUES(106,'2026-12-24T20:08:16+00:00','person','create','stock__items',13,NULL,'{"category": "first_aid", "minimum": 8.0, "name": "N95 masks", "unit": "masks"}',NULL);
INSERT INTO "core__audit" VALUES(107,'2026-12-24T20:08:16+00:00','person','create','stock__lots',13,NULL,'{"item": 13, "place": 7, "quantity": 10.0, "unit": "masks"}',NULL);
INSERT INTO "core__audit" VALUES(108,'2026-12-24T20:08:16+00:00','person','update','stock__items',13,'{"quantity": null}','{"quantity": 10.0}',NULL);
INSERT INTO "core__audit" VALUES(109,'2026-12-24T20:08:16+00:00','person','create','stock__items',14,NULL,'{"category": "toiletries", "name": "Hand sanitizer", "unit": "bottles"}',NULL);
INSERT INTO "core__audit" VALUES(110,'2026-12-24T20:08:16+00:00','person','create','stock__lots',14,NULL,'{"expires": "2026-12-14", "item": 14, "place": 9, "quantity": 1.0, "unit": "bottles"}',NULL);
INSERT INTO "core__audit" VALUES(111,'2026-12-24T20:08:16+00:00','person','update','stock__items',14,'{"expires": null, "quantity": null}','{"expires": "2026-12-14", "quantity": 1.0}',NULL);
INSERT INTO "core__audit" VALUES(112,'2026-12-24T20:08:16+00:00','person','create','stock__items',15,NULL,'{"category": "toiletries", "minimum": 12.0, "name": "Toilet paper", "unit": "rolls"}',NULL);
INSERT INTO "core__audit" VALUES(113,'2026-12-24T20:08:16+00:00','person','create','stock__lots',15,NULL,'{"item": 15, "place": 11, "quantity": 24.0, "unit": "rolls"}',NULL);
INSERT INTO "core__audit" VALUES(114,'2026-12-24T20:08:16+00:00','person','update','stock__items',15,'{"quantity": null}','{"quantity": 24.0}',NULL);
INSERT INTO "core__audit" VALUES(115,'2026-12-24T20:08:16+00:00','person','create','stock__items',16,NULL,'{"category": "power", "minimum": 4.0, "name": "Flashlights", "unit": "flashlights"}',NULL);
INSERT INTO "core__audit" VALUES(116,'2026-12-24T20:08:16+00:00','person','create','stock__lots',16,NULL,'{"item": 16, "place": 8, "quantity": 4.0, "unit": "flashlights"}',NULL);
INSERT INTO "core__audit" VALUES(117,'2026-12-24T20:08:16+00:00','person','update','stock__items',16,'{"quantity": null}','{"quantity": 4.0}',NULL);
INSERT INTO "core__audit" VALUES(118,'2026-12-24T20:08:16+00:00','person','create','stock__items',17,NULL,'{"category": "power", "minimum": 6.0, "name": "D batteries", "unit": "batteries"}',NULL);
INSERT INTO "core__audit" VALUES(119,'2026-12-24T20:08:16+00:00','person','create','stock__lots',17,NULL,'{"item": 17, "place": 7, "quantity": 2.0, "unit": "batteries"}',NULL);
INSERT INTO "core__audit" VALUES(120,'2026-12-24T20:08:16+00:00','person','update','stock__items',17,'{"quantity": null}','{"quantity": 2.0}',NULL);
INSERT INTO "core__audit" VALUES(121,'2026-12-24T20:08:16+00:00','person','create','stock__items',18,NULL,'{"category": "power", "minimum": 1.0, "name": "Portable power station", "notes": "Keeps Rosa''s phone and a fan going. Charge monthly.", "unit": "units"}',NULL);
INSERT INTO "core__audit" VALUES(122,'2026-12-24T20:08:16+00:00','person','create','stock__lots',18,NULL,'{"item": 18, "place": 7, "quantity": 1.0, "unit": "units"}',NULL);
INSERT INTO "core__audit" VALUES(123,'2026-12-24T20:08:16+00:00','person','update','stock__items',18,'{"quantity": null}','{"quantity": 1.0}',NULL);
INSERT INTO "core__audit" VALUES(124,'2026-12-24T20:08:16+00:00','person','create','stock__items',19,NULL,'{"category": "power", "minimum": 1.0, "name": "Hand-crank radio", "unit": "radios"}',NULL);
INSERT INTO "core__audit" VALUES(125,'2026-12-24T20:08:16+00:00','person','create','stock__lots',19,NULL,'{"item": 19, "place": 7, "quantity": 1.0, "unit": "radios"}',NULL);
INSERT INTO "core__audit" VALUES(126,'2026-12-24T20:08:16+00:00','person','update','stock__items',19,'{"quantity": null}','{"quantity": 1.0}',NULL);
INSERT INTO "core__audit" VALUES(127,'2026-12-24T20:08:16+00:00','person','create','stock__items',20,NULL,'{"category": "pet", "minimum": 12.0, "name": "Cat food (Luna)", "unit": "cans"}',NULL);
INSERT INTO "core__audit" VALUES(128,'2026-12-24T20:08:16+00:00','person','create','stock__lots',20,NULL,'{"expires": "2027-10-20", "item": 20, "place": 6, "quantity": 12.0, "unit": "cans"}',NULL);
INSERT INTO "core__audit" VALUES(129,'2026-12-24T20:08:16+00:00','person','update','stock__items',20,'{"expires": null, "quantity": null}','{"expires": "2027-10-20", "quantity": 12.0}',NULL);
INSERT INTO "core__audit" VALUES(130,'2026-12-24T20:08:16+00:00','person','create','stock__items',21,NULL,'{"category": "pet", "minimum": 5.0, "name": "Cat litter", "unit": "lb"}',NULL);
INSERT INTO "core__audit" VALUES(131,'2026-12-24T20:08:16+00:00','person','create','stock__lots',21,NULL,'{"item": 21, "place": 11, "quantity": 10.0, "unit": "lb"}',NULL);
INSERT INTO "core__audit" VALUES(132,'2026-12-24T20:08:16+00:00','person','update','stock__items',21,'{"quantity": null}','{"quantity": 10.0}',NULL);
INSERT INTO "core__audit" VALUES(133,'2026-12-24T20:08:16+00:00','person','create','stock__items',22,NULL,'{"category": "hardware", "name": "Furniture straps", "notes": "For the bookcase and the TV. Fit before the next quake season.", "unit": "packs"}',NULL);
INSERT INTO "core__audit" VALUES(134,'2026-12-24T20:08:16+00:00','person','create','stock__lots',22,NULL,'{"item": 22, "place": 11, "quantity": 2.0, "unit": "packs"}',NULL);
INSERT INTO "core__audit" VALUES(135,'2026-12-24T20:08:16+00:00','person','update','stock__items',22,'{"quantity": null}','{"quantity": 2.0}',NULL);
INSERT INTO "core__audit" VALUES(136,'2026-12-24T20:08:16+00:00','person','create','stock__items',23,NULL,'{"category": "tools", "minimum": 1.0, "name": "Adjustable wrench", "notes": "For the gas shut-off. Kept with the go-bags.", "unit": "wrenches"}',NULL);
INSERT INTO "core__audit" VALUES(137,'2026-12-24T20:08:16+00:00','person','create','stock__lots',23,NULL,'{"item": 23, "place": 7, "quantity": 1.0, "unit": "wrenches"}',NULL);
INSERT INTO "core__audit" VALUES(138,'2026-12-24T20:08:16+00:00','person','update','stock__items',23,'{"quantity": null}','{"quantity": 1.0}',NULL);
INSERT INTO "core__audit" VALUES(139,'2026-12-24T20:08:16+00:00','person','create','stock__items',24,NULL,'{"category": "cleaning", "minimum": 1.0, "name": "Bleach", "unit": "bottles"}',NULL);
INSERT INTO "core__audit" VALUES(140,'2026-12-24T20:08:16+00:00','person','create','stock__lots',24,NULL,'{"item": 24, "place": 9, "quantity": 1.0, "unit": "bottles"}',NULL);
INSERT INTO "core__audit" VALUES(141,'2026-12-24T20:08:16+00:00','person','update','stock__items',24,'{"quantity": null}','{"quantity": 1.0}',NULL);
INSERT INTO "core__audit" VALUES(142,'2026-12-24T20:08:16+00:00','person','create','stock__items',25,NULL,'{"category": "tools", "name": "Car emergency kit", "notes": "Jumper cables, a flashlight, a warning triangle and a blanket.", "unit": "kits"}',NULL);
INSERT INTO "core__audit" VALUES(143,'2026-12-24T20:08:16+00:00','person','create','stock__lots',25,NULL,'{"item": 25, "place": 10, "quantity": 1.0, "unit": "kits"}',NULL);
INSERT INTO "core__audit" VALUES(144,'2026-12-24T20:08:16+00:00','person','update','stock__items',25,'{"quantity": null}','{"quantity": 1.0}',NULL);
INSERT INTO "core__audit" VALUES(145,'2026-12-24T20:08:16+00:00','person','create','stock__movements',1,NULL,'{"amount": 7.6, "currency": "USD", "happened_on": "2026-12-04", "item": 1, "lot": 1, "notes": "Two more jugs.", "paid_total": 258, "price": 258, "price_basis": "total", "reason": "bought", "unit": "litres"}',NULL);
INSERT INTO "core__audit" VALUES(146,'2026-12-24T20:08:16+00:00','person','update','stock__lots',1,'{"quantity": 15.1}','{"quantity": 22.7}',NULL);
INSERT INTO "core__audit" VALUES(147,'2026-12-24T20:08:16+00:00','person','update','stock__items',1,'{"quantity": 15.1}','{"quantity": 22.7}',NULL);
INSERT INTO "core__audit" VALUES(148,'2026-12-24T20:08:16+00:00','person','create','stock__movements',2,NULL,'{"amount": 60.0, "currency": null, "happened_on": "2026-11-29", "item": 9, "lot": 9, "notes": "Monthly refill from Bayview Pharmacy.", "paid_total": null, "price_basis": null, "reason": "bought", "unit": "tablets"}',NULL);
INSERT INTO "core__audit" VALUES(149,'2026-12-24T20:08:16+00:00','person','update','stock__lots',9,'{"quantity": 0}','{"quantity": 60.0}',NULL);
INSERT INTO "core__audit" VALUES(150,'2026-12-24T20:08:16+00:00','person','update','stock__items',9,'{"expires": null, "quantity": 0.0}','{"expires": "2027-10-20", "quantity": 60.0}',NULL);
INSERT INTO "core__audit" VALUES(151,'2026-12-24T20:08:16+00:00','person','create','stock__movements',3,NULL,'{"amount": 40.0, "currency": null, "happened_on": "2026-12-19", "item": 9, "lot": 9, "notes": "Topped up the pill organiser.", "paid_total": null, "price_basis": null, "reason": "used", "unit": "tablets"}',NULL);
INSERT INTO "core__audit" VALUES(152,'2026-12-24T20:08:16+00:00','person','update','stock__lots',9,'{"quantity": 60.0}','{"quantity": 20.0}',NULL);
INSERT INTO "core__audit" VALUES(153,'2026-12-24T20:08:16+00:00','person','update','stock__items',9,'{"quantity": 60.0}','{"quantity": 20.0}',NULL);
INSERT INTO "core__audit" VALUES(154,'2026-12-24T20:08:16+00:00','person','create','stock__movements',4,NULL,'{"amount": 4.0, "currency": null, "happened_on": "2026-12-21", "item": 6, "lot": 6, "paid_total": null, "price_basis": null, "reason": "used", "unit": "cans"}',NULL);
INSERT INTO "core__audit" VALUES(155,'2026-12-24T20:08:16+00:00','person','update','stock__lots',6,'{"quantity": 6.0}','{"quantity": 2.0}',NULL);
INSERT INTO "core__audit" VALUES(156,'2026-12-24T20:08:16+00:00','person','update','stock__items',6,'{"quantity": 6.0}','{"quantity": 2.0}',NULL);
INSERT INTO "core__audit" VALUES(157,'2026-12-24T20:08:16+00:00','person','create','stock__movements',5,NULL,'{"amount": 8.0, "currency": null, "happened_on": "2026-12-22", "item": 20, "lot": 20, "paid_total": null, "price_basis": null, "reason": "used", "unit": "cans"}',NULL);
INSERT INTO "core__audit" VALUES(158,'2026-12-24T20:08:16+00:00','person','update','stock__lots',20,'{"quantity": 12.0}','{"quantity": 4.0}',NULL);
INSERT INTO "core__audit" VALUES(159,'2026-12-24T20:08:16+00:00','person','update','stock__items',20,'{"quantity": 12.0}','{"quantity": 4.0}',NULL);
INSERT INTO "core__audit" VALUES(160,'2026-12-24T20:08:16+00:00','person','create','stock__movements',6,NULL,'{"amount": 1.0, "currency": "USD", "happened_on": "2026-12-23", "item": 7, "lot": 7, "notes": "Weekly shop.", "paid_total": 349, "price": 349, "price_basis": "total", "reason": "bought", "unit": "packs"}',NULL);
INSERT INTO "core__audit" VALUES(161,'2026-12-24T20:08:16+00:00','person','update','stock__lots',7,'{"quantity": 0}','{"quantity": 1.0}',NULL);
INSERT INTO "core__audit" VALUES(162,'2026-12-24T20:08:16+00:00','person','update','stock__items',7,'{"expires": null, "quantity": 0.0}','{"expires": "2026-12-28", "quantity": 1.0}',NULL);
INSERT INTO "core__audit" VALUES(163,'2026-12-24T20:08:16+00:00','person','create','medical__kits',1,NULL,'{"kept": "home", "last_checked": "2026-11-14", "name": "Apartment first aid kit", "next_check": "2027-01-13", "place": 7}',NULL);
INSERT INTO "core__audit" VALUES(164,'2026-12-24T20:08:16+00:00','person','create','medical__kit_checks',1,NULL,'{"checked_by": 1, "checked_on": "2026-11-14", "kit": 1, "next_check": "2027-01-13", "notes": "Checked contents and wrote replacement needs in Stock."}',NULL);
INSERT INTO "core__audit" VALUES(165,'2026-12-24T20:08:16+00:00','person','create','medical__training',1,NULL,'{"completed_on": "2026-01-08", "course": "cpr", "person": 2, "provider": "Example Training Centre", "renew_by": "2027-02-02"}',NULL);
INSERT INTO "core__audit" VALUES(166,'2026-12-24T20:08:16+00:00','person','create','home_layout__exits',1,NULL,'{"floor": "Third floor", "name": "Apartment door", "place": 2, "route": "Out of the door, turn left; the stairwell is at the end of the corridor. Rosa needs someone with her on the stairs."}',NULL);
INSERT INTO "core__audit" VALUES(167,'2026-12-24T20:08:16+00:00','person','create','home_layout__shutoffs',1,NULL,'{"how_to_find": "Under the kitchen sink, at the back on the left.", "kind": "water", "name": "Apartment water valve", "place": 6}',NULL);
INSERT INTO "core__audit" VALUES(168,'2026-12-24T20:08:16+00:00','person','create','home_layout__shutoffs',2,NULL,'{"how_to_find": "Behind the coats, on the right-hand wall.", "kind": "power", "name": "Breaker panel", "place": 7}',NULL);
INSERT INTO "core__audit" VALUES(169,'2026-12-24T20:08:16+00:00','person','create','home_layout__shutoffs',3,NULL,'{"how_to_find": "Behind the stove, low on the wall.", "kind": "gas", "name": "Gas valve for the stove", "place": 1}',NULL);
INSERT INTO "core__audit" VALUES(170,'2026-12-24T20:08:16+00:00','person','create','home_layout__equipment',1,NULL,'{"kind": "smoke_alarm", "last_tested": "2026-11-29", "name": "Hallway smoke alarm", "next_check": "2027-02-27", "place": 2}',NULL);
INSERT INTO "core__audit" VALUES(171,'2026-12-24T20:08:16+00:00','person','create','home_layout__equipment',2,NULL,'{"kind": "smoke_alarm", "last_tested": "2026-11-29", "name": "Bedroom smoke alarm", "next_check": "2027-02-27", "place": 3}',NULL);
INSERT INTO "core__audit" VALUES(172,'2026-12-24T20:08:16+00:00','person','create','home_layout__equipment',3,NULL,'{"kind": "go_bag", "name": "Earthquake go-bags", "next_check": "2027-01-18", "notes": "One bag each, plus Luna''s carrier.", "place": 7}',NULL);
INSERT INTO "core__audit" VALUES(173,'2026-12-24T20:08:16+00:00','person','create','home_layout__equipment',4,NULL,'{"kind": "fire_extinguisher", "name": "Kitchen fire extinguisher", "place": 6}',NULL);
INSERT INTO "core__audit" VALUES(174,'2026-12-24T20:08:16+00:00','person','create','home_layout__meters',1,NULL,'{"how_to_find": "Inside the hall closet.", "kind": "electricity", "name": "Apartment electricity meter", "place": 7}',NULL);
INSERT INTO "core__audit" VALUES(175,'2026-12-24T20:08:16+00:00','person','create','vehicles__vehicles',1,NULL,'{"emergency_kit": 25, "name": "Household car", "notes": "Parked in the building''s lot. Carlos and Maria both drive it.", "registration": "DEMO-US-001", "registration_due": "2027-04-23", "roadside_contact": 14}',NULL);
INSERT INTO "core__audit" VALUES(176,'2026-12-24T20:08:16+00:00','person','create','vehicles__insurance',1,NULL,'{"name": "Auto insurance", "renew_by": "2027-01-15", "vehicle": 1}',NULL);
INSERT INTO "core__audit" VALUES(177,'2026-12-24T20:08:16+00:00','person','create','vehicles__services',1,NULL,'{"last_done": "2026-09-15", "name": "Oil change and inspection", "next_due": "2027-03-09", "vehicle": 1}',NULL);
INSERT INTO "core__audit" VALUES(178,'2026-12-24T20:08:16+00:00','person','create','vehicle_running__readings',1,NULL,'{"distance": 62100, "read_at": "2026-12-23T08:30:00", "unit": "mi", "vehicle": 1}',NULL);
INSERT INTO "core__audit" VALUES(179,'2026-12-24T20:08:16+00:00','person','create','vehicle_running__estimates',1,NULL,'{"amount": 19000, "kind": "independent", "quoted_on": "2026-12-23", "service": 1}',NULL);
INSERT INTO "core__audit" VALUES(180,'2026-12-24T20:08:16+00:00','person','create','documents__copy_places',1,NULL,'{"name": "Solicitor''s office"}',NULL);
INSERT INTO "core__audit" VALUES(181,'2026-12-24T20:08:16+00:00','person','create','documents__copy_places',2,NULL,'{"name": "Shared family drive"}',NULL);
INSERT INTO "core__audit" VALUES(182,'2026-12-24T20:08:16+00:00','person','create','documents__documents',1,NULL,'{"kind": "insurance", "name": "Apartment insurance policy", "place": 7, "renew_by": "2027-02-07"}',NULL);
INSERT INTO "core__audit" VALUES(183,'2026-12-24T20:08:16+00:00','person','create','documents__documents',2,NULL,'{"holder": 4, "kind": "other", "name": "Rosa''s care papers", "notes": "A copy goes with Rosa to appointments.", "place": 3}',NULL);
INSERT INTO "core__audit" VALUES(184,'2026-12-24T20:08:16+00:00','person','create','documents__documents',3,NULL,'{"copies": [1, 2], "holder": 1, "kind": "property", "name": "Lease agreement", "place": 7, "renew_by": "2027-05-23"}',NULL);
INSERT INTO "core__audit" VALUES(185,'2026-12-24T20:08:16+00:00','person','create','home_care__jobs',1,NULL,'{"kind": "heating_cooling", "last_done": "2026-11-09", "name": "Air conditioner filter", "next_due": "2027-02-07", "notes": "Wash it before the summer heat. Rosa''s room needs the air conditioning most.", "place": 2, "who_does_it": 2}',NULL);
INSERT INTO "core__audit" VALUES(186,'2026-12-24T20:08:16+00:00','person','create','home_care__jobs',2,NULL,'{"kind": "other", "name": "Dryer vent clean", "next_due": "2027-05-23", "notes": "The building arranges it; the manager sends the date.", "place": 5, "who_does_it": 13}',NULL);
INSERT INTO "core__audit" VALUES(187,'2026-12-24T20:08:16+00:00','person','create','home_care__work_done',1,NULL,'{"done_by": 2, "done_on": "2026-11-09", "job": 1, "notes": "Washed and dried the filter."}',NULL);
INSERT INTO "core__audit" VALUES(188,'2026-12-24T20:08:16+00:00','person','create','lent_out__loans',1,NULL,'{"borrower": 5, "due_back": "2026-12-31", "lent_on": "2026-12-21", "name": "Folding trolley", "status": "out"}',NULL);
INSERT INTO "core__audit" VALUES(189,'2026-12-24T20:08:16+00:00','person','create','garden__beds',1,NULL,'{"name": "Balcony pot", "place": 12}',NULL);
INSERT INTO "core__audit" VALUES(190,'2026-12-24T20:08:16+00:00','person','create','garden__crops',1,NULL,'{"name": "Basil", "variety": "Example green"}',NULL);
INSERT INTO "core__audit" VALUES(191,'2026-12-24T20:08:16+00:00','person','create','garden__plantings',1,NULL,'{"bed": 1, "crop": 1, "name": "Balcony basil 2026", "planted_on": "2026-11-09", "quantity": 1}',NULL);
INSERT INTO "core__audit" VALUES(192,'2026-12-24T20:08:16+00:00','person','create','garden__harvests',1,NULL,'{"amount": 1.0, "harvested_on": "2026-12-21", "planting": 1, "unit": "bunches"}',NULL);
INSERT INTO "core__audit" VALUES(193,'2026-12-24T20:08:16+00:00','person','create','garden__jobs',1,NULL,'{"bed": 1, "done": 0, "due_on": "2026-12-29", "title": "Check pot"}',NULL);
INSERT INTO "core__audit" VALUES(194,'2026-12-24T20:08:16+00:00','person','create','utilities__services',1,NULL,'{"account_last4": "\u2022\u2022\u2022\u20220102", "fault_contact": 16, "kind": "electricity", "meter": 1, "name": "Apartment electricity", "provider": 15}',NULL);
INSERT INTO "core__audit" VALUES(195,'2026-12-24T20:08:16+00:00','person','create','utilities__readings',1,NULL,'{"read_on": "2026-08-26", "reading": 18044.0, "service": 1, "unit": "kwh"}',NULL);
INSERT INTO "core__audit" VALUES(196,'2026-12-24T20:08:16+00:00','person','create','utilities__readings',2,NULL,'{"read_on": "2026-09-25", "reading": 18310.7, "service": 1, "unit": "kwh"}',NULL);
INSERT INTO "core__audit" VALUES(197,'2026-12-24T20:08:16+00:00','person','create','utilities__readings',3,NULL,'{"read_on": "2026-10-25", "reading": 18562.9, "service": 1, "unit": "kwh"}',NULL);
INSERT INTO "core__audit" VALUES(198,'2026-12-24T20:08:16+00:00','person','create','utilities__readings',4,NULL,'{"read_on": "2026-11-24", "reading": 18821.3, "service": 1, "unit": "kwh"}',NULL);
INSERT INTO "core__audit" VALUES(199,'2026-12-24T20:08:16+00:00','person','create','utilities__readings',5,NULL,'{"read_on": "2026-12-19", "reading": 19034.8, "service": 1, "unit": "kwh"}',NULL);
INSERT INTO "core__audit" VALUES(200,'2026-12-24T20:08:16+00:00','person','create','bills_insurance__commitments',1,NULL,'{"amount": 21000, "category": "contents", "covers": "Broad example contents description; check the policy for limits", "frequency": "yearly", "kind": "policy", "name": "Contents insurance", "next_due": "2027-02-04", "reference_last4": "\u2022\u2022\u2022\u20225528"}',NULL);
INSERT INTO "core__audit" VALUES(201,'2026-12-24T20:08:16+00:00','person','create','site_capabilities__capabilities',1,NULL,'{"importance": "essential", "name": "Drinking water", "place": 11, "purpose": "Water to drink if the taps stop."}',NULL);
INSERT INTO "core__audit" VALUES(202,'2026-12-24T20:08:16+00:00','person','create','site_capabilities__capabilities',2,NULL,'{"name": "Keeping in touch"}',NULL);
INSERT INTO "core__audit" VALUES(203,'2026-12-24T20:08:16+00:00','person','create','site_capabilities__scenarios',1,NULL,'{"duration_days": 3, "name": "Power out for three days", "owner": 1}',NULL);
INSERT INTO "core__audit" VALUES(204,'2026-12-24T20:08:16+00:00','person','create','site_capabilities__needs',1,NULL,'{"capability": 1, "priority": "first", "scenario": 1}',NULL);
INSERT INTO "core__audit" VALUES(205,'2026-12-24T20:08:16+00:00','person','create','site_capabilities__supports',1,NULL,'{"capability": 1, "item": 1, "name": "Water jugs in the locker", "role": "main"}',NULL);
INSERT INTO "core__audit" VALUES(206,'2026-12-24T20:08:16+00:00','person','create','site_capabilities__followups',1,NULL,'{"capability": 1, "due_on": "2027-01-07", "owner": 2, "status": "open", "what": "Look at the use-by dates on the water jugs"}',NULL);
INSERT INTO "core__audit" VALUES(207,'2026-12-24T20:08:16+00:00','person','create','readiness__answers',1,NULL,'{"answer": "not_yet", "answered_on": "2026-12-21", "note": "Review Rosa''s equipment needs with the household.", "prompt": "power-medical-power", "review_on": "2027-01-20"}',NULL);
INSERT INTO "core__audit" VALUES(208,'2026-12-24T20:08:16+00:00','person','create','readiness__answers',2,NULL,'{"answer": "not_yet", "answered_on": "2026-12-14", "note": "Bags are by the apartment entry.", "prompt": "leaving-go-bags", "review_on": "2027-01-13"}',NULL);
INSERT INTO "core__audit" VALUES(209,'2026-12-24T20:08:16+00:00','person','create','readiness__drill_runs',1,NULL,'{"practised_on": "2026-12-19", "review_on": "2027-06-22", "scenario": "power-72-hours", "scenario_version": 1, "started_on": "2026-12-19", "status": "practised"}',NULL);
INSERT INTO "core__audit" VALUES(210,'2026-12-24T20:08:16+00:00','person','create','routines__routines',1,NULL,'{"first_due": "2026-12-11", "last_done": "2026-12-18", "name": "Sort the recycling", "next_due": "2026-12-25", "paused": 0, "place": 1, "repeat_count": 1, "repeat_unit": "weeks", "who": 5}',NULL);
INSERT INTO "core__audit" VALUES(211,'2026-12-24T20:08:16+00:00','person','create','home_inventory__belongings',1,NULL,'{"bought_on": "2025-11-19", "make_model": "ExampleBook Air", "name": "Apartment laptop", "paid": 76000, "quantity": 1, "receipt_kept": "Paperwork folder", "room": 3, "serial": "DEMO-GARCIA-LAPTOP-01"}',NULL);
INSERT INTO "core__audit" VALUES(212,'2026-12-24T20:08:16+00:00','person','create','home_inventory__belongings',2,NULL,'{"make_model": "Example Cook 3", "name": "Rice cooker", "quantity": 1, "room": 6}',NULL);
INSERT INTO "core__audit" VALUES(213,'2026-12-24T20:08:16+00:00','person','create','grab_list__things',1,NULL,'{"carrier": 1, "item": 3, "name": "Earthquake go-bag", "place": 7, "priority": "first", "rank": 1}',NULL);
INSERT INTO "core__audit" VALUES(214,'2026-12-24T20:08:16+00:00','person','create','grab_list__things',2,NULL,'{"carrier": 1, "document": 1, "name": "Apartment insurance policy", "notes": "Invented private note: the folder is in the top drawer.", "priority": "first", "private_place": "Green box on the top shelf", "rank": 2}',NULL);
INSERT INTO "core__audit" VALUES(215,'2026-12-24T20:08:16+00:00','person','create','grab_list__things',3,NULL,'{"carrier": 2, "name": "Luna and her carrier", "place": 8, "priority": "next", "rank": 1}',NULL);
INSERT INTO "core__audit" VALUES(216,'2026-12-24T20:08:16+00:00','person','create','grab_list__things',4,NULL,'{"carrier": 2, "document": 2, "name": "Rosa''s care papers", "priority": "next", "private_place": "Folder beside the bed", "rank": 2}',NULL);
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
CREATE TABLE core__connection_crossings (
    connection_id INTEGER NOT NULL REFERENCES core__connections(id) ON DELETE CASCADE,
    span TEXT NOT NULL,
    list_name TEXT NOT NULL,
    what TEXT NOT NULL CHECK (what IN ('read', 'suggested')),
    records INTEGER NOT NULL CHECK (records >= 0),
    requests INTEGER NOT NULL CHECK (requests >= 0),
    PRIMARY KEY (connection_id, span, list_name, what)
) WITHOUT ROWID;
CREATE TABLE core__connection_crossings_sensitive (
    connection_id INTEGER NOT NULL REFERENCES core__connections(id) ON DELETE CASCADE,
    span TEXT NOT NULL,
    list_name TEXT NOT NULL,
    records INTEGER NOT NULL CHECK (records >= 0),
    PRIMARY KEY (connection_id, span, list_name)
) WITHOUT ROWID;
CREATE TABLE core__connection_lists (
    connection_id INTEGER NOT NULL REFERENCES core__connections(id) ON DELETE CASCADE,
    list_name TEXT NOT NULL,
    PRIMARY KEY (connection_id, list_name)
) WITHOUT ROWID;
CREATE TABLE core__connection_sensitive (
    connection_id INTEGER NOT NULL REFERENCES core__connections(id) ON DELETE CASCADE,
    list_name TEXT NOT NULL,
    detail TEXT NOT NULL,
    given_at TEXT NOT NULL,
    given_by TEXT NOT NULL CHECK (length(given_by) = 36),
    PRIMARY KEY (connection_id, list_name, detail)
) WITHOUT ROWID;
CREATE TABLE "core__connections" (
    id INTEGER PRIMARY KEY,
    key_id TEXT NOT NULL UNIQUE,
    slug TEXT NOT NULL UNIQUE,
    name TEXT NOT NULL,
    access TEXT NOT NULL CHECK (access IN ('read', 'suggest')),
    modules TEXT NOT NULL DEFAULT '[]',
    created_at TEXT NOT NULL,
    last_used_at TEXT,
    revoked_at TEXT
, rotated_at TEXT, key_pending_at TEXT, key_generation INTEGER NOT NULL DEFAULT 0, health_yes_at TEXT, access_hints_yes_at TEXT, kind TEXT NOT NULL DEFAULT 'program'
    CHECK (kind IN ('program', 'device', 'person')), every_list INTEGER NOT NULL DEFAULT 0 CHECK (every_list IN (0, 1)));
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
    helper_id INTEGER NOT NULL REFERENCES "core__connections"(id),
    day TEXT NOT NULL,
    extra INTEGER NOT NULL CHECK (extra > 0),
    granted_at TEXT NOT NULL,
    granted_by TEXT NOT NULL
);
CREATE TABLE "core__helper_batches" (
    id INTEGER PRIMARY KEY,
    kind TEXT NOT NULL DEFAULT 'helper' CHECK (kind IN ('helper', 'import')),
    helper_id INTEGER REFERENCES "core__connections"(id),
    source_name TEXT,
    request_key TEXT NOT NULL,
    body_hash TEXT NOT NULL,
    why TEXT NOT NULL,
    created_at TEXT NOT NULL, receipt_json TEXT, finished_at TEXT, repeat_ok_json TEXT,
    UNIQUE (helper_id, request_key),
    CHECK ((kind = 'helper' AND helper_id IS NOT NULL AND source_name IS NULL)
        OR (kind = 'import' AND helper_id IS NULL AND source_name IS NOT NULL))
);
CREATE TABLE core__looked_at_kept (
    id INTEGER PRIMARY KEY,
    day TEXT NOT NULL CHECK (length(day) = 10),
    module TEXT NOT NULL CHECK (length(module) BETWEEN 1 AND 60),
    looked_at INTEGER NOT NULL CHECK (looked_at >= 0),
    fit INTEGER NOT NULL CHECK (fit >= looked_at),
    kept_at TEXT NOT NULL,
    UNIQUE (module, day)
);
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
INSERT INTO "core__migrations" VALUES('core',1,'core_tables','90a6691d253f366c93e37ce1b75f13dba6d49584fac67ac42f7226d5a5f4bbe1','2026-12-24T20:08:15+00:00');
INSERT INTO "core__migrations" VALUES('core',2,'audit_history','6c6e5ed62bcfeeec1e75bdb39c15cef5316c2383a5a1aec82592076c3858a173','2026-12-24T20:08:15+00:00');
INSERT INTO "core__migrations" VALUES('core',3,'helpers','40ed1ab7689e2ca1a21918553045ea5bd62688afbae551764bff98e2890c1fc8','2026-12-24T20:08:15+00:00');
INSERT INTO "core__migrations" VALUES('core',4,'import_batches','7dcd2d51cf388a4c083a6312e22f41cdf4aad75fd9951b5fc3002ae757097fcc','2026-12-24T20:08:15+00:00');
INSERT INTO "core__migrations" VALUES('core',5,'helper_key_rotation','a89e024aa663e01707b3e7d9db0e2639bf7861ccdb88344ec51fc1f9462eb98e','2026-12-24T20:08:15+00:00');
INSERT INTO "core__migrations" VALUES('core',6,'proposal_source_lines','f1fae15d7dc63032028c3867d8620600f254fcc0eca5a137414eadfe160ebf03','2026-12-24T20:08:15+00:00');
INSERT INTO "core__migrations" VALUES('core',7,'sync_identity','33fed08686d953047eb52d618acb0b5866175a2aea9d7e8fedcfdbd0321243f0','2026-12-24T20:08:15+00:00');
INSERT INTO "core__migrations" VALUES('core',8,'helper_daily_allowance','c42ed8bf0348accd1178caa2ee66136c324281cd2de64909e50270f54f2491bc','2026-12-24T20:08:15+00:00');
INSERT INTO "core__migrations" VALUES('core',9,'receipt_lines_and_repeats','9f29bcf5793fc8051d55d80d73b38505bde573113b00c3cb7580f78dfca6779a','2026-12-24T20:08:15+00:00');
INSERT INTO "core__migrations" VALUES('core',10,'reminder_moves','62a37e205ce06b46c32dae5fce8dc71238570f27abbc3cd7bb88c5c1f7ed4ab6','2026-12-24T20:08:15+00:00');
INSERT INTO "core__migrations" VALUES('core',11,'sharing_choices','fbb9611e9718141ee7221f6ceb7f7102f4eced41726f2d4be7eb7ecb89b69495','2026-12-24T20:08:15+00:00');
INSERT INTO "core__migrations" VALUES('core',12,'page_layouts','213dd805cb546d5622c04367f3e3e6c55e0a0732436a38620b7a3eab5cc94493','2026-12-24T20:08:15+00:00');
INSERT INTO "core__migrations" VALUES('core',13,'my_views','03b2513ef2b5bb88e8e28e1932d51d1dbc13b132eab7f1e19a91c878d59b6d85','2026-12-24T20:08:15+00:00');
INSERT INTO "core__migrations" VALUES('core',14,'change_suggestions','f1b848aedcfcdeb611a3e0194a9bf0d99a727412092656fe0e09ba0bf9ff8295','2026-12-24T20:08:15+00:00');
INSERT INTO "core__migrations" VALUES('core',15,'shopping_list','d0d6fe4bdebbcd4f2608b10a551118f5f3d90903150de5cad536ca3ec7fe4154','2026-12-24T20:08:15+00:00');
INSERT INTO "core__migrations" VALUES('core',16,'complete_through','ac33bb7125b04619cbdca183281e336326afb33400352be98f9ae4a4dd4e2b19','2026-12-24T20:08:15+00:00');
INSERT INTO "core__migrations" VALUES('core',17,'seasonal_ticks','781c8e0d2910c313335ddfb12a1a0ea2381850cded266b047baa32befd8d2d51','2026-12-24T20:08:15+00:00');
INSERT INTO "core__migrations" VALUES('core',18,'cover_kept','023714ebaa62204c00e76b76a0c5d0c79df2c503f4b423f8a1dd50df87d92aca','2026-12-24T20:08:15+00:00');
INSERT INTO "core__migrations" VALUES('core',19,'low_kept','39988300f154037d6e066540a7f636ff8dc441a9a62955c9c14ef0fb08bbdfc7','2026-12-24T20:08:15+00:00');
INSERT INTO "core__migrations" VALUES('core',20,'looked_at_kept','f3e2de59d9ba0573a1607d359c4da6695d5b90aa7b44c34b9a0eef6d113276c8','2026-12-24T20:08:15+00:00');
INSERT INTO "core__migrations" VALUES('core',21,'sync_consents','23dca1b5f274d67479c7557909424671387950e980c8b870a10393dca7a14a50','2026-12-24T20:08:15+00:00');
INSERT INTO "core__migrations" VALUES('core',22,'helper_consents','e44bca843906190c2dfd32386bd5beffc8f8c11c4e0509b99d83a09c96877a62','2026-12-24T20:08:15+00:00');
INSERT INTO "core__migrations" VALUES('core',23,'helper_lists','af2be8d31596e5e5843ef5dd5741ce1bb2c04de4432867f3814a153734d57a3f','2026-12-24T20:08:15+00:00');
INSERT INTO "core__migrations" VALUES('core',24,'users','181be95a7ba20aa1944e53eded319dad72b23fbf9f555e242dcd7b98394f4ef9','2026-12-24T20:08:15+00:00');
INSERT INTO "core__migrations" VALUES('core',25,'view_purpose','20d9c2d370005d134e3db46f8fea9a0801eb50c496a15ff301871ea53b27d2ab','2026-12-24T20:08:15+00:00');
INSERT INTO "core__migrations" VALUES('core',26,'view_who','2848d7d0a9281f578630298bc34b9486031dcdac076610c1bfd4db56d93f5000','2026-12-24T20:08:15+00:00');
INSERT INTO "core__migrations" VALUES('core',27,'sensitive_marks','67278016d161df9b6f7fa6ec356549ebb1d87f3008e10f1115081ca633b5e4d0','2026-12-24T20:08:15+00:00');
INSERT INTO "core__migrations" VALUES('core',28,'connections','54f38ffe0e856ae8a95193e42cb1e74fbad6b9908497b3d6e1ccbbd22086494f','2026-12-24T20:08:15+00:00');
INSERT INTO "core__migrations" VALUES('core',29,'connection_crossings','377b9a0013fe8f3669e931c0323c45c3e21269c5f6626ad5a6baa30d1a3e0f67','2026-12-24T20:08:15+00:00');
INSERT INTO "core__migrations" VALUES('core',30,'passwords','40709d3a9395f76912353b7bb6fc3b0e8e5d888b4aaee10dd2672f87610c9d0d','2026-12-24T20:08:15+00:00');
INSERT INTO "core__migrations" VALUES('core',31,'sensitive_yes','ecf8c3acf0612b226800f0d2e90c22b82e35e4f943eff63e00ff150a3b140cac','2026-12-24T20:08:15+00:00');
INSERT INTO "core__migrations" VALUES('people',1,'first_tables','8a1068c9acc757d8eb54ef7683f899752093e3103503b25f5f99cda5fe28a052','2026-12-24T20:08:16+00:00');
INSERT INTO "core__migrations" VALUES('stock',1,'first_tables','14f0e017a4fa8391a1e206a667ab1f25b5a1d1ba044dc9e09baf05beda8c879c','2026-12-24T20:08:16+00:00');
INSERT INTO "core__migrations" VALUES('stock',2,'stock_in_and_out','44151527841e9680fa4d14e0c550dfd9c2365d8d9b0e195a9dd26e27081bd44d','2026-12-24T20:08:16+00:00');
INSERT INTO "core__migrations" VALUES('stock',3,'drinking_water','54a31d8fe1b0533ec5e9119176c753fb2e1f759bf5e858e290fca091059f8b4d','2026-12-24T20:08:16+00:00');
INSERT INTO "core__migrations" VALUES('stock',4,'places_inside_places','dc69648a82c766e7a1d39fc4ddf3578836e4bf4eb4948a36e01ebe7242224658','2026-12-24T20:08:16+00:00');
INSERT INTO "core__migrations" VALUES('stock',5,'batches','74d5f779363b2e03105b58bd78e6c582e37fa5603d414c9124e5c1b15cbf0396','2026-12-24T20:08:16+00:00');
INSERT INTO "core__migrations" VALUES('stock',6,'connections_between_places','fc114b65c122c877219ef016a336a00b782d668a11e857f9a493ae263de649a4','2026-12-24T20:08:16+00:00');
INSERT INTO "core__migrations" VALUES('stock',7,'way_out_sketch_facts','379958f3ee2e466f9d7960acb7aaf7709b138d22bac87ebbfa2d106d4c16c290','2026-12-24T20:08:16+00:00');
INSERT INTO "core__migrations" VALUES('stock',8,'purchase_prices','4f515991cac39158b0d47ec4c6adf533d890ab754cf90befacbe9ae5bc56009e','2026-12-24T20:08:16+00:00');
INSERT INTO "core__migrations" VALUES('stock',9,'money_back','e8f9af135ec8bb46d19a4c1a6f1fe037468427ba00b1ab034d7bca885c764dc9','2026-12-24T20:08:16+00:00');
INSERT INTO "core__migrations" VALUES('stock',10,'unit_kept_with_amounts','f5e34cf3746a5c4ecf8fd329d061abca01dd88c1b64b51a016bc9d57ff4cddd1','2026-12-24T20:08:16+00:00');
INSERT INTO "core__migrations" VALUES('stock',11,'on_order','8cf50b5fcfdf56ac6de5572cd6e6715b4effc431442a08a55b99ec52ba9b2035','2026-12-24T20:08:16+00:00');
INSERT INTO "core__migrations" VALUES('vehicles',1,'first_tables','1fbb274be067463ce3c1829dc71cabff26812a10d3f8ffdbd6fe18e659293542','2026-12-24T20:08:16+00:00');
INSERT INTO "core__migrations" VALUES('vehicles',2,'services_done','f19df3e072648a7dfb4beb6abdd9517354f721f2039aac9f2aea7f5fb33be3b9','2026-12-24T20:08:16+00:00');
INSERT INTO "core__migrations" VALUES('bills_insurance',1,'initial','d5edb81bd543b8ad0c5bbf85fe789ec466bb25e0e9c34e8c2da76b1f4f4b24cd','2026-12-24T20:08:16+00:00');
INSERT INTO "core__migrations" VALUES('bills_insurance',2,'last_four_digits','cbca79bb254ffac2899dc42b427c36ec25d01ce37657f9212a07e93eaa8e28ba','2026-12-24T20:08:16+00:00');
INSERT INTO "core__migrations" VALUES('bills_insurance',3,'set_aside_from','3171d13693d16427c0854eec860ec47e917d38376231a6378695412d605bb201','2026-12-24T20:08:16+00:00');
INSERT INTO "core__migrations" VALUES('collections',1,'first_tables','e85017f401aa70c1f88112e6b5d37e97fefea790d327b77c4e6a0c878f0c238a','2026-12-24T20:08:16+00:00');
INSERT INTO "core__migrations" VALUES('documents',1,'first_tables','5a1474ba8ac58d100f057dfe726acc022cdf3bad86fcb66cc3d9f72fb6b33a03','2026-12-24T20:08:16+00:00');
INSERT INTO "core__migrations" VALUES('documents',2,'copies_also_kept','363eed3a028579c4c9d6c0be3ff503820f7ae476ee7ef736bb86fca995721f25','2026-12-24T20:08:16+00:00');
INSERT INTO "core__migrations" VALUES('garden',1,'first_tables','e113474cab6a73ef5468b6cd273c90d40c54f9024bd088ae82f445e0b755e3d9','2026-12-24T20:08:16+00:00');
INSERT INTO "core__migrations" VALUES('garden',2,'done_on','21683f883d6442a8ef171081054645c61f0de802ffac650bd5febd03c381137b','2026-12-24T20:08:16+00:00');
INSERT INTO "core__migrations" VALUES('garden',3,'who_does_it','3024ceb29ecbd53b7cfc42666b88d66cd5abde91a4c51ee511565f66ee36bb59','2026-12-24T20:08:16+00:00');
INSERT INTO "core__migrations" VALUES('grab_list',1,'first_tables','b751461b0dd9d0b22cee7dd382a898da78b96c5de296209d75790471c0ad2b95','2026-12-24T20:08:16+00:00');
INSERT INTO "core__migrations" VALUES('home_care',1,'first_tables','2402ccd888b4731856affe6f78820a69b49117c78e7f7a8cc28b1d3f526f9c08','2026-12-24T20:08:16+00:00');
INSERT INTO "core__migrations" VALUES('home_care',2,'repeat_choice','06d7e0783b0147d6c8fadacfc6c59e50c9f5fa0a5d61f924a847b43d9ef2653a','2026-12-24T20:08:16+00:00');
INSERT INTO "core__migrations" VALUES('home_care',3,'keep_due_by','2677c42392ee3de0e2d41d53d045b79e9f268f5e660df29a8555a6586f76ee33','2026-12-24T20:08:16+00:00');
INSERT INTO "core__migrations" VALUES('home_inventory',1,'initial','c7b925ab49d2d074c8c687b65639ebb8b05951e4df0ca911c985ed8456cd5b42','2026-12-24T20:08:16+00:00');
INSERT INTO "core__migrations" VALUES('home_layout',1,'first_tables','63f91a407ad2cd0392705cf5299849869b9b4258999b9133b1de5024822d0f58','2026-12-24T20:08:16+00:00');
INSERT INTO "core__migrations" VALUES('home_layout',2,'private_access_details','62884d547edc152839ffc812e0612b3366904db873c98803e4d20429673134c2','2026-12-24T20:08:16+00:00');
INSERT INTO "core__migrations" VALUES('home_layout',3,'who_to_ask_instead_of_codes','8904f3bf37662ad581c01eb4147a8ab7eab26e4eb2d35f62278dff141ef38a2a','2026-12-24T20:08:16+00:00');
INSERT INTO "core__migrations" VALUES('lent_out',1,'first_tables','198c2b9507175df7dfa314b587201fda77e857b6d4767a2f0ea2c7c2322cddb0','2026-12-24T20:08:16+00:00');
INSERT INTO "core__migrations" VALUES('medical',1,'first_tables','a506430e78ad19b54883852a5dc1e3089ceb56371e5a1011b055e53025daffb1','2026-12-24T20:08:16+00:00');
INSERT INTO "core__migrations" VALUES('medical',2,'where_kits_are_kept','b3a80d483126f678394b2dc34d4f182f2b63ea0e854b846316e095452ecd2f1a','2026-12-24T20:08:16+00:00');
INSERT INTO "core__migrations" VALUES('medical',3,'keep_due_by','a6f93ad0d932aa93511bd19b3712e0a63e231cb9b1d7e911c65ea0d872a636cc','2026-12-24T20:08:16+00:00');
INSERT INTO "core__migrations" VALUES('medicine_doses',1,'initial','faf387dc367c4bf5ec1ab24182b06360efd982dcfab3c6def6a5abe58b0785cf','2026-12-24T20:08:16+00:00');
INSERT INTO "core__migrations" VALUES('medicine_plan',1,'initial','e14667cfd7b6d117218272298df31102c3284053b991a7d2d4166d430a159ab4','2026-12-24T20:08:16+00:00');
INSERT INTO "core__migrations" VALUES('medicine_plan',2,'marks_and_window','f0270c5abe3f3047646406988934ca8e2ae6bed27e30a8c625813be701d1b9ed','2026-12-24T20:08:16+00:00');
INSERT INTO "core__migrations" VALUES('money',1,'initial','5993174e6a945012757f71999ea6aefd5c230093ef9c381716cd615acd3eb2ad','2026-12-24T20:08:16+00:00');
INSERT INTO "core__migrations" VALUES('money',2,'bank_file_layouts','09fe5e07ed77612feb7c94259240eb62a7ced3ca6ac83922d747776fdf52625e','2026-12-24T20:08:16+00:00');
INSERT INTO "core__migrations" VALUES('money',3,'monthly_plans','c0b16bbd5fc1ab3a09d99768afb9088e40925a9c2eb261a026323d56b001d1b5','2026-12-24T20:08:16+00:00');
INSERT INTO "core__migrations" VALUES('money',4,'money_back_links','9777b35ad95def55a81ee03c934cfa771ec5a8bab505278d12a555f27a752a43','2026-12-24T20:08:16+00:00');
INSERT INTO "core__migrations" VALUES('money',5,'vehicle_link','3456fb875ec49e1cad88b21d95a89f77e099a56555528d6fe8e9440b1264e10e','2026-12-24T20:08:16+00:00');
INSERT INTO "core__migrations" VALUES('person_visits',1,'first_tables','3879b8dd9991cf62ef0c3b38b6170c5fc42fde95181b5f73fed47ece4c6e7175','2026-12-24T20:08:16+00:00');
INSERT INTO "core__migrations" VALUES('pets',1,'first_tables','e93cc29bf8602b4d8c6622105d7a9ea93c3035def2dcf538d1ca2b56d18e4bd0','2026-12-24T20:08:16+00:00');
INSERT INTO "core__migrations" VALUES('pets',2,'weight_unit_kept','9e323f0245190eee35e55497587eac3b6eb7bd0f3d93d49f39847ed683a6fbf3','2026-12-24T20:08:16+00:00');
INSERT INTO "core__migrations" VALUES('pets',3,'tell_me_if_the_weight_crosses','734a69a756b3db9e7e457eef607a3f4be160c6055b77e38044a38896b37e03f3','2026-12-24T20:08:16+00:00');
INSERT INTO "core__migrations" VALUES('pets',4,'notes_on_charts','443ac7ba44321bb6261482ecb9295f0ae2cb173eb09af06768be5937c7ca9eff','2026-12-24T20:08:16+00:00');
INSERT INTO "core__migrations" VALUES('pets',5,'leave_days_out','292db747b531c32e388da8f9ed5451258ca8d670aeb413a35fc505caa1056f75','2026-12-24T20:08:16+00:00');
INSERT INTO "core__migrations" VALUES('pets',6,'target_weight_with_percent','f5cdf1556ff6cfb4d16274b9daca0c0588a3205c8975ab8918d0f9724763ac13','2026-12-24T20:08:16+00:00');
INSERT INTO "core__migrations" VALUES('pet_feeding',1,'initial','751d61e43f4169a0f75ab15f6307b0073eb51b3b2dd4b63482151ed013bc9c8c','2026-12-24T20:08:16+00:00');
INSERT INTO "core__migrations" VALUES('pet_feeding',2,'weeks_checked_complete','0345c864ae7250e2190c6eeecf9f031c2349b62cfdf9f7e0cd1435e60dfc6921','2026-12-24T20:08:16+00:00');
INSERT INTO "core__migrations" VALUES('pet_feeding',3,'food_and_weight_notes','6b0df5152575b489e5e7c95565df405ad1adf6f47823ba31e71d7325ee6e5f81','2026-12-24T20:08:16+00:00');
INSERT INTO "core__migrations" VALUES('pet_feeding',4,'food_taken_from_stock','9b29fdec8536f4c4c6b847f27dc9a9172988d34daa4f3a57abc05e0aebcc3499','2026-12-24T20:08:16+00:00');
INSERT INTO "core__migrations" VALUES('pet_treatment_plan',1,'initial','c08acec9810015b800f91a8d027c3715767a090632b761d563b593e2179f75b5','2026-12-24T20:08:16+00:00');
INSERT INTO "core__migrations" VALUES('readiness',1,'first_tables','7c17a473095110fcb3651257f936156f2e1a7722dcb4e3ce048a8882a29b5452','2026-12-24T20:08:16+00:00');
INSERT INTO "core__migrations" VALUES('readiness',2,'drill_runs','97be34827d85596b5d388feffd943a4aae3b6fdc219b1a35009537a9f18930b8','2026-12-24T20:08:16+00:00');
INSERT INTO "core__migrations" VALUES('routines',1,'first_tables','772c30e6742afbb76e08ec4729b21ce29b9f5c16417d2638860951a748b44f34','2026-12-24T20:08:16+00:00');
INSERT INTO "core__migrations" VALUES('site_capabilities',1,'first_tables','572d6bcc2938eaae11f3e10cd8ed964ca4f21ecdb4c7bb6b42b64c99ebf5ec77','2026-12-24T20:08:16+00:00');
INSERT INTO "core__migrations" VALUES('utilities',1,'initial','54d6d071e00347965d1850938ca909d3681ee4cf7879c41be4f259fc06ae438f','2026-12-24T20:08:16+00:00');
INSERT INTO "core__migrations" VALUES('utilities',2,'last_four_digits','d646555bcae95ca953799894527a6f211b087715d635adc55468035854ac551a','2026-12-24T20:08:16+00:00');
INSERT INTO "core__migrations" VALUES('utilities',3,'meter_readings','da510f79c7cdcaf99a12b581a8774bb4a5620acfe5709777e5ec803b15287b67','2026-12-24T20:08:16+00:00');
INSERT INTO "core__migrations" VALUES('vehicle_running',1,'update_tables','d24121d2bcfbb48a97dc7b12edca4793aff3f9fd1a0b88b7eca9e900016da938','2026-12-24T20:08:16+00:00');
INSERT INTO "core__migrations" VALUES('vehicle_running',2,'fuel_and_complete_months','b87f0a89e6995bf03d6bc53c487deb19c7fc79d60e8b0f1dfd5a1a958b71b579','2026-12-24T20:08:16+00:00');
INSERT INTO "core__migrations" VALUES('vehicle_running',3,'notes_on_charts','e5d410349ac758d88cd494d34f7cae7bd86f832acbf3abbd1e5b4c1c0f137de4','2026-12-24T20:08:16+00:00');
INSERT INTO "core__migrations" VALUES('vehicle_running',4,'leave_days_out','2fb29bc3459420dc9471af40802e126c6e4d6c49a71b708b6eed3b66cd243e19','2026-12-24T20:08:16+00:00');
INSERT INTO "core__migrations" VALUES('wine',1,'first_tables','610b47af3338c6b9f996e647ebb49e391050dda391a7a7e6ebfdc659f62858e3','2026-12-24T20:08:16+00:00');
INSERT INTO "core__migrations" VALUES('wins',1,'first_tables','9e5e75f6a031fe6c35c6eb396c060d4953a01cd32e99e6e49c73fc1f412172b5','2026-12-24T20:08:16+00:00');
CREATE TABLE core__modules (
    name TEXT PRIMARY KEY,
    version TEXT NOT NULL,
    enabled INTEGER NOT NULL DEFAULT 1,
    first_seen_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);
INSERT INTO "core__modules" VALUES('people','1.0.0',1,'2026-12-24T20:08:16+00:00','2026-12-24T20:08:16+00:00');
INSERT INTO "core__modules" VALUES('stock','1.3.0',1,'2026-12-24T20:08:16+00:00','2026-12-24T20:08:16+00:00');
INSERT INTO "core__modules" VALUES('vehicles','1.2.0',1,'2026-12-24T20:08:16+00:00','2026-12-24T20:08:16+00:00');
INSERT INTO "core__modules" VALUES('bills_insurance','1.0.0',1,'2026-12-24T20:08:16+00:00','2026-12-24T20:08:16+00:00');
INSERT INTO "core__modules" VALUES('collections','1.1.0',0,'2026-12-24T20:08:16+00:00','2026-12-24T20:08:16+00:00');
INSERT INTO "core__modules" VALUES('documents','1.0.0',1,'2026-12-24T20:08:16+00:00','2026-12-24T20:08:16+00:00');
INSERT INTO "core__modules" VALUES('garden','1.3.0',1,'2026-12-24T20:08:16+00:00','2026-12-24T20:08:16+00:00');
INSERT INTO "core__modules" VALUES('grab_list','1.0.0',1,'2026-12-24T20:08:16+00:00','2026-12-24T20:08:16+00:00');
INSERT INTO "core__modules" VALUES('home_care','1.2.0',1,'2026-12-24T20:08:16+00:00','2026-12-24T20:08:16+00:00');
INSERT INTO "core__modules" VALUES('home_inventory','1.0.0',1,'2026-12-24T20:08:16+00:00','2026-12-24T20:08:16+00:00');
INSERT INTO "core__modules" VALUES('home_layout','1.2.0',1,'2026-12-24T20:08:16+00:00','2026-12-24T20:08:16+00:00');
INSERT INTO "core__modules" VALUES('lent_out','1.1.0',1,'2026-12-24T20:08:16+00:00','2026-12-24T20:08:16+00:00');
INSERT INTO "core__modules" VALUES('medical','1.1.0',1,'2026-12-24T20:08:16+00:00','2026-12-24T20:08:16+00:00');
INSERT INTO "core__modules" VALUES('medicine_doses','1.0.0',1,'2026-12-24T20:08:16+00:00','2026-12-24T20:08:16+00:00');
INSERT INTO "core__modules" VALUES('medicine_plan','1.0.0',1,'2026-12-24T20:08:16+00:00','2026-12-24T20:08:16+00:00');
INSERT INTO "core__modules" VALUES('money','1.0.0',0,'2026-12-24T20:08:16+00:00','2026-12-24T20:08:16+00:00');
INSERT INTO "core__modules" VALUES('person_visits','1.1.0',1,'2026-12-24T20:08:16+00:00','2026-12-24T20:08:16+00:00');
INSERT INTO "core__modules" VALUES('pets','1.2.0',1,'2026-12-24T20:08:16+00:00','2026-12-24T20:08:16+00:00');
INSERT INTO "core__modules" VALUES('pet_feeding','1.1.0',1,'2026-12-24T20:08:16+00:00','2026-12-24T20:08:16+00:00');
INSERT INTO "core__modules" VALUES('pet_treatment_plan','1.0.0',1,'2026-12-24T20:08:16+00:00','2026-12-24T20:08:16+00:00');
INSERT INTO "core__modules" VALUES('readiness','1.1.0',1,'2026-12-24T20:08:16+00:00','2026-12-24T20:08:16+00:00');
INSERT INTO "core__modules" VALUES('routines','1.0.0',1,'2026-12-24T20:08:16+00:00','2026-12-24T20:08:16+00:00');
INSERT INTO "core__modules" VALUES('site_capabilities','0.1.0',1,'2026-12-24T20:08:16+00:00','2026-12-24T20:08:16+00:00');
INSERT INTO "core__modules" VALUES('utilities','1.3.0',1,'2026-12-24T20:08:16+00:00','2026-12-24T20:08:16+00:00');
INSERT INTO "core__modules" VALUES('vehicle_running','1.1.0',1,'2026-12-24T20:08:16+00:00','2026-12-24T20:08:16+00:00');
INSERT INTO "core__modules" VALUES('wine','1.1.0',0,'2026-12-24T20:08:16+00:00','2026-12-24T20:08:16+00:00');
INSERT INTO "core__modules" VALUES('wins','1.1.0',0,'2026-12-24T20:08:16+00:00','2026-12-24T20:08:16+00:00');
CREATE TABLE core__page_layouts (
    page_kind TEXT NOT NULL,
    card_key TEXT NOT NULL,
    position INTEGER NOT NULL,
    hidden INTEGER NOT NULL DEFAULT 0 CHECK (hidden IN (0, 1)),
    width INTEGER CHECK (width IS NULL OR width IN (1, 2, 3)),
    updated_at TEXT NOT NULL,
    PRIMARY KEY (page_kind, card_key)
);
CREATE TABLE core__password_log (
    id INTEGER PRIMARY KEY,
    at TEXT NOT NULL,
    actor TEXT NOT NULL,
    action TEXT NOT NULL,
    user_uid TEXT
);
CREATE TABLE core__passwords (
    user_uid TEXT PRIMARY KEY CHECK (length(user_uid) = 36),
    password_hash TEXT NOT NULL CHECK (password_hash LIKE 'scrypt$%'),
    first INTEGER NOT NULL DEFAULT 0 CHECK (first IN (0, 1)),
    recovery_hash TEXT CHECK (recovery_hash IS NULL OR recovery_hash LIKE 'scrypt$%'),
    set_at TEXT NOT NULL,
    wrong_tries INTEGER NOT NULL DEFAULT 0 CHECK (wrong_tries >= 0),
    wait_until TEXT,
    version INTEGER NOT NULL DEFAULT 1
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
CREATE TABLE core__sensitive_marks (
    id INTEGER PRIMARY KEY,
    list_name TEXT NOT NULL,
    detail TEXT NOT NULL,
    marked_at TEXT NOT NULL,
    UNIQUE (list_name, detail)
);
CREATE TABLE core__settings (
    key TEXT PRIMARY KEY,
    value TEXT NOT NULL,
    updated_at TEXT NOT NULL
);
INSERT INTO "core__settings" VALUES('connections.earlier_ticks','{"at": "2026-12-24T20:08:16+00:00", "notice": false}','2026-12-24T20:08:16+00:00');
INSERT INTO "core__settings" VALUES('household.pets','1','2026-12-24T20:08:16+00:00');
INSERT INTO "core__settings" VALUES('household.country','"United States"','2026-12-24T20:08:16+00:00');
INSERT INTO "core__settings" VALUES('household.region','"California"','2026-12-24T20:08:16+00:00');
INSERT INTO "core__settings" VALUES('household.home_type','"apartment"','2026-12-24T20:08:16+00:00');
INSERT INTO "core__settings" VALUES('household.storeys','1','2026-12-24T20:08:16+00:00');
INSERT INTO "core__settings" VALUES('household.mobility_needs','true','2026-12-24T20:08:16+00:00');
INSERT INTO "core__settings" VALUES('household.hazards','["earthquake", "heat", "power"]','2026-12-24T20:08:16+00:00');
INSERT INTO "core__settings" VALUES('backups.second_copy','false','2026-12-24T20:08:16+00:00');
INSERT INTO "core__settings" VALUES('setup.done','true','2026-12-24T20:08:16+00:00');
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
CREATE TABLE core__sync_consents (
    id INTEGER PRIMARY KEY,
    pairing_id TEXT NOT NULL CHECK (length(pairing_id) = 36),
    name TEXT NOT NULL CHECK (length(name) BETWEEN 1 AND 60),
    agreed_by TEXT NOT NULL CHECK (length(agreed_by) BETWEEN 1 AND 60),
    agreed_at TEXT NOT NULL,
    household_id TEXT NOT NULL,
    epoch INTEGER NOT NULL,
    exchange_schema INTEGER NOT NULL,
    audit_mark INTEGER NOT NULL DEFAULT 0,
    rules TEXT NOT NULL,
    modules TEXT NOT NULL
);
CREATE TABLE core__sync_epochs (
    epoch INTEGER PRIMARY KEY,
    started_at TEXT NOT NULL,
    reason TEXT NOT NULL,
    new_ids INTEGER NOT NULL DEFAULT 0
);
INSERT INTO "core__sync_epochs" VALUES(1,'2026-12-24T20:08:16+00:00','Permanent record IDs started on this computer.',0);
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
INSERT INTO "core__sync_state" VALUES('household_id','33ccfc25-065c-4f56-b14d-32afb02f3826','2026-12-24T20:08:16+00:00');
INSERT INTO "core__sync_state" VALUES('exchange_schema','1','2026-12-24T20:08:16+00:00');
INSERT INTO "core__sync_state" VALUES('epoch','1','2026-12-24T20:08:16+00:00');
CREATE TABLE core__sync_tables (
    table_name TEXT PRIMARY KEY,
    since TEXT NOT NULL
);
INSERT INTO "core__sync_tables" VALUES('people__people','2026-12-24T20:08:16+00:00');
INSERT INTO "core__sync_tables" VALUES('people__roles','2026-12-24T20:08:16+00:00');
INSERT INTO "core__sync_tables" VALUES('people__important_info','2026-12-24T20:08:16+00:00');
INSERT INTO "core__sync_tables" VALUES('stock__places','2026-12-24T20:08:16+00:00');
INSERT INTO "core__sync_tables" VALUES('stock__items','2026-12-24T20:08:16+00:00');
INSERT INTO "core__sync_tables" VALUES('stock__lots','2026-12-24T20:08:16+00:00');
INSERT INTO "core__sync_tables" VALUES('stock__movements','2026-12-24T20:08:16+00:00');
INSERT INTO "core__sync_tables" VALUES('stock__refunds','2026-12-24T20:08:16+00:00');
INSERT INTO "core__sync_tables" VALUES('stock__orders','2026-12-24T20:08:16+00:00');
INSERT INTO "core__sync_tables" VALUES('stock__connections','2026-12-24T20:08:16+00:00');
INSERT INTO "core__sync_tables" VALUES('vehicles__vehicles','2026-12-24T20:08:16+00:00');
INSERT INTO "core__sync_tables" VALUES('vehicles__insurance','2026-12-24T20:08:16+00:00');
INSERT INTO "core__sync_tables" VALUES('vehicles__services','2026-12-24T20:08:16+00:00');
INSERT INTO "core__sync_tables" VALUES('vehicles__services_done','2026-12-24T20:08:16+00:00');
INSERT INTO "core__sync_tables" VALUES('bills_insurance__commitments','2026-12-24T20:08:16+00:00');
INSERT INTO "core__sync_tables" VALUES('collections__collections','2026-12-24T20:08:16+00:00');
INSERT INTO "core__sync_tables" VALUES('collections__items','2026-12-24T20:08:16+00:00');
INSERT INTO "core__sync_tables" VALUES('documents__documents','2026-12-24T20:08:16+00:00');
INSERT INTO "core__sync_tables" VALUES('documents__copy_places','2026-12-24T20:08:16+00:00');
INSERT INTO "core__sync_tables" VALUES('garden__beds','2026-12-24T20:08:16+00:00');
INSERT INTO "core__sync_tables" VALUES('garden__crops','2026-12-24T20:08:16+00:00');
INSERT INTO "core__sync_tables" VALUES('garden__plantings','2026-12-24T20:08:16+00:00');
INSERT INTO "core__sync_tables" VALUES('garden__harvests','2026-12-24T20:08:16+00:00');
INSERT INTO "core__sync_tables" VALUES('garden__jobs','2026-12-24T20:08:16+00:00');
INSERT INTO "core__sync_tables" VALUES('grab_list__things','2026-12-24T20:08:16+00:00');
INSERT INTO "core__sync_tables" VALUES('home_care__jobs','2026-12-24T20:08:16+00:00');
INSERT INTO "core__sync_tables" VALUES('home_care__work_done','2026-12-24T20:08:16+00:00');
INSERT INTO "core__sync_tables" VALUES('home_inventory__belongings','2026-12-24T20:08:16+00:00');
INSERT INTO "core__sync_tables" VALUES('home_layout__exits','2026-12-24T20:08:16+00:00');
INSERT INTO "core__sync_tables" VALUES('home_layout__shutoffs','2026-12-24T20:08:16+00:00');
INSERT INTO "core__sync_tables" VALUES('home_layout__equipment','2026-12-24T20:08:16+00:00');
INSERT INTO "core__sync_tables" VALUES('home_layout__meters','2026-12-24T20:08:16+00:00');
INSERT INTO "core__sync_tables" VALUES('lent_out__loans','2026-12-24T20:08:16+00:00');
INSERT INTO "core__sync_tables" VALUES('medical__kits','2026-12-24T20:08:16+00:00');
INSERT INTO "core__sync_tables" VALUES('medical__kit_checks','2026-12-24T20:08:16+00:00');
INSERT INTO "core__sync_tables" VALUES('medical__training','2026-12-24T20:08:16+00:00');
INSERT INTO "core__sync_tables" VALUES('medicine_doses__doses','2026-12-24T20:08:16+00:00');
INSERT INTO "core__sync_tables" VALUES('medicine_plan__plans','2026-12-24T20:08:16+00:00');
INSERT INTO "core__sync_tables" VALUES('medicine_plan__marks','2026-12-24T20:08:16+00:00');
INSERT INTO "core__sync_tables" VALUES('money__accounts','2026-12-24T20:08:16+00:00');
INSERT INTO "core__sync_tables" VALUES('money__transactions','2026-12-24T20:08:16+00:00');
INSERT INTO "core__sync_tables" VALUES('money__transfers','2026-12-24T20:08:16+00:00');
INSERT INTO "core__sync_tables" VALUES('money__categories','2026-12-24T20:08:16+00:00');
INSERT INTO "core__sync_tables" VALUES('money__tags','2026-12-24T20:08:16+00:00');
INSERT INTO "core__sync_tables" VALUES('money__bank_layouts','2026-12-24T20:08:16+00:00');
INSERT INTO "core__sync_tables" VALUES('money__budgets','2026-12-24T20:08:16+00:00');
INSERT INTO "core__sync_tables" VALUES('money__money_back','2026-12-24T20:08:16+00:00');
INSERT INTO "core__sync_tables" VALUES('person_visits__visits','2026-12-24T20:08:16+00:00');
INSERT INTO "core__sync_tables" VALUES('pets__pets','2026-12-24T20:08:16+00:00');
INSERT INTO "core__sync_tables" VALUES('pets__treatments','2026-12-24T20:08:16+00:00');
INSERT INTO "core__sync_tables" VALUES('pets__given','2026-12-24T20:08:16+00:00');
INSERT INTO "core__sync_tables" VALUES('pets__weigh_ins','2026-12-24T20:08:16+00:00');
INSERT INTO "core__sync_tables" VALUES('pets__chart_notes','2026-12-24T20:08:16+00:00');
INSERT INTO "core__sync_tables" VALUES('pets__vet_visits','2026-12-24T20:08:16+00:00');
INSERT INTO "core__sync_tables" VALUES('pet_feeding__servings','2026-12-24T20:08:16+00:00');
INSERT INTO "core__sync_tables" VALUES('pet_feeding__complete_weeks','2026-12-24T20:08:16+00:00');
INSERT INTO "core__sync_tables" VALUES('pet_feeding__compare_notes','2026-12-24T20:08:16+00:00');
INSERT INTO "core__sync_tables" VALUES('pet_feeding__stock_foods','2026-12-24T20:08:16+00:00');
INSERT INTO "core__sync_tables" VALUES('pet_treatment_plan__doses','2026-12-24T20:08:16+00:00');
INSERT INTO "core__sync_tables" VALUES('pet_treatment_plan__plans','2026-12-24T20:08:16+00:00');
INSERT INTO "core__sync_tables" VALUES('pet_treatment_plan__marks','2026-12-24T20:08:16+00:00');
INSERT INTO "core__sync_tables" VALUES('readiness__answers','2026-12-24T20:08:16+00:00');
INSERT INTO "core__sync_tables" VALUES('readiness__drill_runs','2026-12-24T20:08:16+00:00');
INSERT INTO "core__sync_tables" VALUES('readiness__drill_steps','2026-12-24T20:08:16+00:00');
INSERT INTO "core__sync_tables" VALUES('routines__routines','2026-12-24T20:08:16+00:00');
INSERT INTO "core__sync_tables" VALUES('routines__times','2026-12-24T20:08:16+00:00');
INSERT INTO "core__sync_tables" VALUES('site_capabilities__capabilities','2026-12-24T20:08:16+00:00');
INSERT INTO "core__sync_tables" VALUES('site_capabilities__scenarios','2026-12-24T20:08:16+00:00');
INSERT INTO "core__sync_tables" VALUES('site_capabilities__needs','2026-12-24T20:08:16+00:00');
INSERT INTO "core__sync_tables" VALUES('site_capabilities__supports','2026-12-24T20:08:16+00:00');
INSERT INTO "core__sync_tables" VALUES('site_capabilities__dependencies','2026-12-24T20:08:16+00:00');
INSERT INTO "core__sync_tables" VALUES('site_capabilities__demands','2026-12-24T20:08:16+00:00');
INSERT INTO "core__sync_tables" VALUES('site_capabilities__resupplies','2026-12-24T20:08:16+00:00');
INSERT INTO "core__sync_tables" VALUES('site_capabilities__followups','2026-12-24T20:08:16+00:00');
INSERT INTO "core__sync_tables" VALUES('utilities__services','2026-12-24T20:08:16+00:00');
INSERT INTO "core__sync_tables" VALUES('utilities__readings','2026-12-24T20:08:16+00:00');
INSERT INTO "core__sync_tables" VALUES('vehicle_running__readings','2026-12-24T20:08:16+00:00');
INSERT INTO "core__sync_tables" VALUES('vehicle_running__estimates','2026-12-24T20:08:16+00:00');
INSERT INTO "core__sync_tables" VALUES('vehicle_running__fuel','2026-12-24T20:08:16+00:00');
INSERT INTO "core__sync_tables" VALUES('vehicle_running__complete_months','2026-12-24T20:08:16+00:00');
INSERT INTO "core__sync_tables" VALUES('vehicle_running__chart_notes','2026-12-24T20:08:16+00:00');
INSERT INTO "core__sync_tables" VALUES('wine__wines','2026-12-24T20:08:16+00:00');
INSERT INTO "core__sync_tables" VALUES('wine__bottles','2026-12-24T20:08:16+00:00');
INSERT INTO "core__sync_tables" VALUES('wine__tastings','2026-12-24T20:08:16+00:00');
INSERT INTO "core__sync_tables" VALUES('wins__wins','2026-12-24T20:08:16+00:00');
CREATE TABLE core__users (
    id INTEGER PRIMARY KEY,
    uid TEXT NOT NULL UNIQUE CHECK (length(uid) = 36),
    name TEXT NOT NULL CHECK (length(name) BETWEEN 1 AND 40),
    role TEXT NOT NULL CHECK (role IN ('owner', 'member')),
    people_global_id TEXT,
    created_at TEXT NOT NULL,
    disabled_at TEXT
);
INSERT INTO "core__users" VALUES(1,'d4be75dc-d587-4f67-91ea-f51b864a404f','Me','owner',NULL,'2026-12-24T20:08:16+00:00',NULL);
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
, purpose TEXT NOT NULL DEFAULT '' CHECK (length(purpose) <= 100), who TEXT NOT NULL DEFAULT 'household' CHECK (who IN ('household', 'only_me')));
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
INSERT INTO "documents__copy_places" VALUES(1,'2026-12-24T20:08:16+00:00','2026-12-24T20:08:16+00:00','confirmed','person',NULL,0,NULL,'Solicitor''s office','9276ec1a-543a-4d05-8eb9-6e20558e6f3f',0);
INSERT INTO "documents__copy_places" VALUES(2,'2026-12-24T20:08:16+00:00','2026-12-24T20:08:16+00:00','confirmed','person',NULL,0,NULL,'Shared family drive','c593799d-769c-4bfc-9757-23e29e271cfa',0);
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
INSERT INTO "documents__documents" VALUES(1,'2026-12-24T20:08:16+00:00','2026-12-24T20:08:16+00:00','confirmed','person',NULL,0,NULL,'Apartment insurance policy','insurance',NULL,7,'2027-02-07',NULL,'35acb77c-1754-462e-b565-33f7bb0c089c',0);
INSERT INTO "documents__documents" VALUES(2,'2026-12-24T20:08:16+00:00','2026-12-24T20:08:16+00:00','confirmed','person',NULL,0,NULL,'Rosa''s care papers','other',4,3,NULL,'A copy goes with Rosa to appointments.','9e075208-03aa-4765-8d9f-d9c7cb8dfb5e',0);
INSERT INTO "documents__documents" VALUES(3,'2026-12-24T20:08:16+00:00','2026-12-24T20:08:16+00:00','confirmed','person',NULL,0,NULL,'Lease agreement','property',1,7,'2027-05-23',NULL,'27ad5e1d-6af6-42be-aafe-86ceebb832cd',0);
CREATE TABLE documents__documents__copies (
    from_id INTEGER NOT NULL REFERENCES documents__documents(id) ON DELETE CASCADE,
    to_id INTEGER NOT NULL REFERENCES documents__copy_places(id) ON DELETE CASCADE,
    PRIMARY KEY (from_id, to_id)
);
INSERT INTO "documents__documents__copies" VALUES(3,1);
INSERT INTO "documents__documents__copies" VALUES(3,2);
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
INSERT INTO "garden__beds" VALUES(1,'2026-12-24T20:08:16+00:00','2026-12-24T20:08:16+00:00','confirmed','person',NULL,0,NULL,'Balcony pot',12,NULL,'b5b8cfc0-f940-4fe6-9c85-aa8e29987461',0);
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
INSERT INTO "garden__crops" VALUES(1,'2026-12-24T20:08:16+00:00','2026-12-24T20:08:16+00:00','confirmed','person',NULL,0,NULL,'Basil','Example green',NULL,'cec001e6-d881-4b63-8202-8abc93db59c2',0);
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
INSERT INTO "garden__harvests" VALUES(1,'2026-12-24T20:08:16+00:00','2026-12-24T20:08:16+00:00','confirmed','person',NULL,0,NULL,1,'2026-12-21',1.0,'bunches',NULL,'32ef56da-ba73-479a-a7ff-3b435091c37e',0);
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
, done_on TEXT, who_does_it INTEGER, global_id TEXT, row_revision INTEGER NOT NULL DEFAULT 0);
INSERT INTO "garden__jobs" VALUES(1,'2026-12-24T20:08:16+00:00','2026-12-24T20:08:16+00:00','confirmed','person',NULL,0,NULL,'Check pot',1,'2026-12-29',0,NULL,NULL,NULL,'94bf9853-0bff-49dc-b983-c134c1a74508',0);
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
INSERT INTO "garden__plantings" VALUES(1,'2026-12-24T20:08:16+00:00','2026-12-24T20:08:16+00:00','confirmed','person',NULL,0,NULL,'Balcony basil 2026',1,1,'2026-11-09',1,NULL,'2dc78599-353b-4ba1-acdc-d91765c57a17',0);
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
INSERT INTO "grab_list__things" VALUES(1,'2026-12-24T20:08:16+00:00','2026-12-24T20:08:16+00:00','confirmed','person',NULL,0,NULL,'Earthquake go-bag','first',1,7,NULL,3,NULL,1,NULL,'a0805a58-1a6e-4361-9840-a2afb7556a30',0);
INSERT INTO "grab_list__things" VALUES(2,'2026-12-24T20:08:16+00:00','2026-12-24T20:08:16+00:00','confirmed','person',NULL,0,NULL,'Apartment insurance policy','first',2,NULL,'Green box on the top shelf',NULL,1,1,'Invented private note: the folder is in the top drawer.','9974b27c-5cae-4638-9538-aaf9b529b524',0);
INSERT INTO "grab_list__things" VALUES(3,'2026-12-24T20:08:16+00:00','2026-12-24T20:08:16+00:00','confirmed','person',NULL,0,NULL,'Luna and her carrier','next',1,8,NULL,NULL,NULL,2,NULL,'37f0ee0b-bbce-4d47-91c1-2bb38b5d95ed',0);
INSERT INTO "grab_list__things" VALUES(4,'2026-12-24T20:08:16+00:00','2026-12-24T20:08:16+00:00','confirmed','person',NULL,0,NULL,'Rosa''s care papers','next',2,NULL,'Folder beside the bed',NULL,2,2,NULL,'78783c46-4c3f-44e6-b927-0cfede07690c',0);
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
INSERT INTO "home_care__jobs" VALUES(1,'2026-12-24T20:08:16+00:00','2026-12-24T20:08:16+00:00','confirmed','person',NULL,0,NULL,'Air conditioner filter','heating_cooling',2,2,'2026-11-09','2027-02-07','Wash it before the summer heat. Rosa''s room needs the air conditioning most.',NULL,NULL,'65ae51c2-ac7b-477e-a2fe-823c737bf28e',0);
INSERT INTO "home_care__jobs" VALUES(2,'2026-12-24T20:08:16+00:00','2026-12-24T20:08:16+00:00','confirmed','person',NULL,0,NULL,'Dryer vent clean','other',5,13,NULL,'2027-05-23','The building arranges it; the manager sends the date.',NULL,NULL,'b41ef6d8-0553-4fff-b55e-a1692ee5140d',0);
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
, due_by TEXT, global_id TEXT, row_revision INTEGER NOT NULL DEFAULT 0);
INSERT INTO "home_care__work_done" VALUES(1,'2026-12-24T20:08:16+00:00','2026-12-24T20:08:16+00:00','confirmed','person',NULL,0,NULL,1,'2026-11-09',2,'Washed and dried the filter.',NULL,'6bc86336-e519-4c6b-a7e8-83cad377863b',0);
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
INSERT INTO "home_inventory__belongings" VALUES(1,'2026-12-24T20:08:16+00:00','2026-12-24T20:08:16+00:00','confirmed','person',NULL,0,NULL,'Apartment laptop',3,1,'ExampleBook Air','DEMO-GARCIA-LAPTOP-01','2025-11-19',76000,'Paperwork folder',NULL,NULL,'81813264-e06b-44df-b916-b665eda26da7',0);
INSERT INTO "home_inventory__belongings" VALUES(2,'2026-12-24T20:08:16+00:00','2026-12-24T20:08:16+00:00','confirmed','person',NULL,0,NULL,'Rice cooker',6,1,'Example Cook 3',NULL,NULL,NULL,NULL,NULL,NULL,'cd8e450e-0b02-4a13-9845-fa6d2a27878f',0);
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
INSERT INTO "home_layout__equipment" VALUES(1,'2026-12-24T20:08:16+00:00','2026-12-24T20:08:16+00:00','confirmed','person',NULL,0,NULL,'Hallway smoke alarm','smoke_alarm',2,'2026-11-29',NULL,'2027-02-27',NULL,NULL,NULL,'f80badff-3b65-4261-bac5-b1f461018b61',0);
INSERT INTO "home_layout__equipment" VALUES(2,'2026-12-24T20:08:16+00:00','2026-12-24T20:08:16+00:00','confirmed','person',NULL,0,NULL,'Bedroom smoke alarm','smoke_alarm',3,'2026-11-29',NULL,'2027-02-27',NULL,NULL,NULL,'375ca366-8302-4c21-ae8c-e109fdf69716',0);
INSERT INTO "home_layout__equipment" VALUES(3,'2026-12-24T20:08:16+00:00','2026-12-24T20:08:16+00:00','confirmed','person',NULL,0,NULL,'Earthquake go-bags','go_bag',7,NULL,NULL,'2027-01-18','One bag each, plus Luna''s carrier.',NULL,NULL,'490994c5-ef48-4d94-b289-979ffeeb87a8',0);
INSERT INTO "home_layout__equipment" VALUES(4,'2026-12-24T20:08:16+00:00','2026-12-24T20:08:16+00:00','confirmed','person',NULL,0,NULL,'Kitchen fire extinguisher','fire_extinguisher',6,NULL,NULL,NULL,NULL,NULL,NULL,'d640df52-6f64-46be-8220-a6a5ac3aec50',0);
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
INSERT INTO "home_layout__exits" VALUES(1,'2026-12-24T20:08:16+00:00','2026-12-24T20:08:16+00:00','confirmed','person',NULL,0,NULL,'Apartment door','Third floor',2,'Out of the door, turn left; the stairwell is at the end of the corridor. Rosa needs someone with her on the stairs.',NULL,NULL,NULL,'67488815-d9b6-429c-a730-d805792577dc',0);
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
INSERT INTO "home_layout__meters" VALUES(1,'2026-12-24T20:08:16+00:00','2026-12-24T20:08:16+00:00','confirmed','person',NULL,0,NULL,'Apartment electricity meter','electricity',7,'Inside the hall closet.',NULL,NULL,'7687db28-e3d0-4809-80d6-0efc5ff2e1e9',0);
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
INSERT INTO "home_layout__shutoffs" VALUES(1,'2026-12-24T20:08:16+00:00','2026-12-24T20:08:16+00:00','confirmed','person',NULL,0,NULL,'Apartment water valve','water',6,'Under the kitchen sink, at the back on the left.',NULL,NULL,NULL,'f2865bd4-2d72-4958-a41d-460619b0a7e6',0);
INSERT INTO "home_layout__shutoffs" VALUES(2,'2026-12-24T20:08:16+00:00','2026-12-24T20:08:16+00:00','confirmed','person',NULL,0,NULL,'Breaker panel','power',7,'Behind the coats, on the right-hand wall.',NULL,NULL,NULL,'923de3bb-6fd4-450c-97ae-e678d254bc44',0);
INSERT INTO "home_layout__shutoffs" VALUES(3,'2026-12-24T20:08:16+00:00','2026-12-24T20:08:16+00:00','confirmed','person',NULL,0,NULL,'Gas valve for the stove','gas',1,'Behind the stove, low on the wall.',NULL,NULL,NULL,'3f87ae82-351a-402d-a002-a17f00ca01a1',0);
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
INSERT INTO "lent_out__loans" VALUES(1,'2026-12-24T20:08:16+00:00','2026-12-24T20:08:16+00:00','confirmed','person',NULL,0,NULL,'Folding trolley',NULL,5,'2026-12-21','2026-12-31','out',NULL,NULL,'2818b0b5-d8d7-40ee-8aac-79adccae2099',0);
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
, due_by TEXT, global_id TEXT, row_revision INTEGER NOT NULL DEFAULT 0);
INSERT INTO "medical__kit_checks" VALUES(1,'2026-12-24T20:08:16+00:00','2026-12-24T20:08:16+00:00','confirmed','person',NULL,0,NULL,1,'2026-11-14','2027-01-13',1,'Checked contents and wrote replacement needs in Stock.',NULL,'60c44e61-df2f-4454-aff7-bd6ce825f3a4',0);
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
INSERT INTO "medical__kits" VALUES(1,'2026-12-24T20:08:16+00:00','2026-12-24T20:08:16+00:00','confirmed','person',NULL,0,NULL,'Apartment first aid kit',7,'2026-11-14','2027-01-13',NULL,'home','adb5f847-6510-46f6-8f63-49afbf44bdc5',0);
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
INSERT INTO "medical__training" VALUES(1,'2026-12-24T20:08:16+00:00','2026-12-24T20:08:16+00:00','confirmed','person',NULL,0,NULL,2,'cpr','Example Training Centre','2026-01-08','2027-02-02',NULL,'32c25912-8559-451e-82ac-e75f78f0e748',0);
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
INSERT INTO "medicine_doses__doses" VALUES(1,'2026-12-24T20:08:16+00:00','2026-12-24T20:08:16+00:00','confirmed','person',NULL,0,NULL,4,3,'2026-12-23T08:00:00',1,1.0,'tablet','d5663bbb-ff97-40fd-8413-e88b171e88e3',0);
INSERT INTO "medicine_doses__doses" VALUES(2,'2026-12-24T20:08:16+00:00','2026-12-24T20:08:16+00:00','confirmed','person',NULL,0,NULL,4,3,'2026-12-23T18:30:00',NULL,NULL,NULL,'a851c705-faf4-43df-a27d-e7e05b6267a0',0);
CREATE TABLE medicine_plan__marks (
    id INTEGER PRIMARY KEY,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    review_status TEXT NOT NULL DEFAULT 'confirmed',
    source TEXT NOT NULL DEFAULT 'person',
    batch_id INTEGER,
    edited_by_person INTEGER NOT NULL DEFAULT 0,
    deleted_at TEXT,
    plan INTEGER REFERENCES medicine_plan__plans(id) ON DELETE CASCADE,
    planned_for TEXT,
    mark TEXT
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
, window_hours REAL, global_id TEXT, row_revision INTEGER NOT NULL DEFAULT 0);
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
INSERT INTO "people__important_info" VALUES(1,'2026-12-24T20:08:16+00:00','2026-12-24T20:08:16+00:00','confirmed','person',NULL,0,NULL,4,'care_need','Uses a walker and cannot manage the stairs quickly. Needs someone with her to leave the building; the elevator stops in a power cut.','3f7a0f38-02a9-435e-90f0-f663c068acc9',0);
INSERT INTO "people__important_info" VALUES(2,'2026-12-24T20:08:16+00:00','2026-12-24T20:08:16+00:00','confirmed','person',NULL,0,NULL,4,'condition','Type 2 diabetes. High blood pressure.','ad938f3b-7484-440b-b78e-8d29e7be0f64',0);
INSERT INTO "people__important_info" VALUES(3,'2026-12-24T20:08:16+00:00','2026-12-24T20:08:16+00:00','confirmed','person',NULL,0,NULL,4,'medication','Metformin 500 mg twice a day with meals; lisinopril 10 mg each morning. Pill organiser on the kitchen counter.','441b21d8-0c3c-413c-951d-137ea18b870d',0);
INSERT INTO "people__important_info" VALUES(4,'2026-12-24T20:08:16+00:00','2026-12-24T20:08:16+00:00','confirmed','person',NULL,0,NULL,3,'allergy','Penicillin: rash and swelling.','bf24d35c-724b-4010-8a67-9173f1248cfd',0);
INSERT INTO "people__important_info" VALUES(5,'2026-12-24T20:08:16+00:00','2026-12-24T20:08:16+00:00','confirmed','person',NULL,0,NULL,2,'dietary','Vegetarian.','7585d4ea-ed91-48f8-9931-9d2d015f6722',0);
INSERT INTO "people__important_info" VALUES(6,'2026-12-24T20:08:16+00:00','2026-12-24T20:08:16+00:00','confirmed','person',NULL,0,NULL,6,'access','Spare apartment key. Ask the building manager for the front door code.','cd853352-4d5a-40f9-a73b-afc6dff9aff7',0);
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
INSERT INTO "people__people" VALUES(1,'2026-12-24T20:08:16+00:00','2026-12-24T20:08:16+00:00','confirmed','person',NULL,1,NULL,'Maria Garcia',1,'partner','(415) 555-0101',NULL,'maria.garcia@example.com',NULL,'1979-05-30','Teacher at Lincoln High School. Rosa''s main carer.','70ead12e-aa86-46f7-9874-97d70ecf1e09',0);
INSERT INTO "people__people" VALUES(2,'2026-12-24T20:08:16+00:00','2026-12-24T20:08:16+00:00','confirmed','person',NULL,1,NULL,'Carlos Garcia',1,'partner','(415) 555-0102','(415) 555-0161','carlos.garcia@example.com',NULL,'1977-01-18','Engineer at Globex Corporation, about an hour away by train. The other phone is his desk.','c9a14f75-e97b-408f-962a-fef1f40c5ad4',0);
INSERT INTO "people__people" VALUES(3,'2026-12-24T20:08:16+00:00','2026-12-24T20:08:16+00:00','confirmed','person',NULL,1,NULL,'Sofia Garcia',1,'child','(415) 555-0103',NULL,NULL,NULL,'2010-08-09','Grade 10 at Lincoln High School.','f67411cb-eb56-464b-ab7b-6d6e5719c42b',0);
INSERT INTO "people__people" VALUES(4,'2026-12-24T20:08:16+00:00','2026-12-24T20:08:16+00:00','confirmed','person',NULL,1,NULL,'Rosa Garcia',1,'parent','(415) 555-0104',NULL,NULL,NULL,'1948-12-03','Maria''s mother. Home most days.','1e6660a8-bb16-4e35-8868-10bb20e4909c',0);
INSERT INTO "people__people" VALUES(5,'2026-12-24T20:08:16+00:00','2026-12-24T20:08:16+00:00','confirmed','person',NULL,0,NULL,'Luis Garcia',0,'family','(510) 555-0110',NULL,'luis.garcia@example.org','310 Example Avenue, Oakland',NULL,'Carlos''s brother. Out-of-area contact if local phone lines are busy.','cb495115-b8fd-4f78-a439-1a9b994114ca',0);
INSERT INTO "people__people" VALUES(6,'2026-12-24T20:08:16+00:00','2026-12-24T20:08:16+00:00','confirmed','person',NULL,0,NULL,'Mei Chen',0,'neighbour','(415) 555-0120',NULL,NULL,'Apartment 3B, across the hall',NULL,'Retired nurse. Has a spare key and checks on Rosa.','e639e1b9-a371-4bb2-9ccb-affd8aa2c750',0);
INSERT INTO "people__people" VALUES(7,'2026-12-24T20:08:16+00:00','2026-12-24T20:08:16+00:00','confirmed','person',NULL,0,NULL,'Dr Priya Patel',0,'professional','(415) 555-0130',NULL,NULL,'Bayview Family Clinic, 200 Bay Street',NULL,'Rosa''s and the family''s doctor.','dc9b0db7-ea9b-4340-8776-136365661b40',0);
INSERT INTO "people__people" VALUES(8,'2026-12-24T20:08:16+00:00','2026-12-24T20:08:16+00:00','confirmed','person',NULL,0,NULL,'Bayview Pharmacy',0,'professional','(415) 555-0140',NULL,NULL,NULL,NULL,'Rosa''s prescriptions are on auto-refill.','a6499ebf-abc2-4fcd-a3f8-bfc02cdc9c6a',0);
INSERT INTO "people__people" VALUES(9,'2026-12-24T20:08:16+00:00','2026-12-24T20:08:16+00:00','confirmed','person',NULL,0,NULL,'Dr Kevin Kim',0,'professional',NULL,NULL,NULL,NULL,NULL,'Dentist. Sofia''s braces check every six weeks.','fcc403b3-5dcf-4e8f-838c-58a01ebc554a',0);
INSERT INTO "people__people" VALUES(10,'2026-12-24T20:08:16+00:00','2026-12-24T20:08:16+00:00','confirmed','person',NULL,0,NULL,'Whisker Wellness Vet',0,'professional','(415) 555-0150',NULL,NULL,NULL,NULL,'Luna''s vet.','01ebda8d-a820-4908-a273-7e9782af0add',0);
INSERT INTO "people__people" VALUES(11,'2026-12-24T20:08:16+00:00','2026-12-24T20:08:16+00:00','confirmed','person',NULL,0,NULL,'Globex Corporation',0,'professional','(415) 555-0160',NULL,NULL,NULL,NULL,'Carlos''s work, main reception.','2ed970d6-91ea-495a-80a3-51471b8e7bcf',0);
INSERT INTO "people__people" VALUES(12,'2026-12-24T20:08:16+00:00','2026-12-24T20:08:16+00:00','confirmed','person',NULL,0,NULL,'Lincoln High School',0,'professional','(415) 555-0170',NULL,NULL,NULL,NULL,NULL,'40bd61ce-0fc3-4a64-8f02-a84b2f0d5c7a',0);
INSERT INTO "people__people" VALUES(13,'2026-12-24T20:08:16+00:00','2026-12-24T20:08:16+00:00','confirmed','person',NULL,0,NULL,'Building manager',0,'professional','(415) 555-0180',NULL,NULL,NULL,NULL,'Gas and water shut-off for the building. Elevator problems.','21aa353a-17f5-4ab7-965b-beac5f59c638',0);
INSERT INTO "people__people" VALUES(14,'2026-12-24T20:08:16+00:00','2026-12-24T20:08:16+00:00','confirmed','person',NULL,0,NULL,'Example Roadside Service',0,'professional','(800) 555-0199',NULL,NULL,NULL,NULL,'Roadside help for the household car.','ef19118d-2bf5-4bf7-9cb0-670b5e7bc0c7',0);
INSERT INTO "people__people" VALUES(15,'2026-12-24T20:08:16+00:00','2026-12-24T20:08:16+00:00','confirmed','person',NULL,0,NULL,'Example Power US',0,NULL,'(415) 555-0111',NULL,NULL,NULL,NULL,NULL,'6df860b9-1bfe-4fa5-8c11-79eafeb7df8a',0);
INSERT INTO "people__people" VALUES(16,'2026-12-24T20:08:16+00:00','2026-12-24T20:08:16+00:00','confirmed','person',NULL,0,NULL,'Example Power Faults US',0,NULL,'(415) 555-0112',NULL,NULL,NULL,NULL,NULL,'e01e8f45-4855-4bbe-ab61-3f93d87dcb3e',0);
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
INSERT INTO "people__roles" VALUES(1,'2026-12-24T20:08:16+00:00','2026-12-24T20:08:16+00:00','confirmed','person',NULL,0,NULL,14,'roadside_assistance',9,NULL,'aad6186e-3f25-4b47-9fb8-13b54c5d3a65',0);
INSERT INTO "people__roles" VALUES(2,'2026-12-24T20:08:16+00:00','2026-12-24T20:08:16+00:00','confirmed','person',NULL,0,NULL,5,'emergency_contact',1,'Out of area: easier to reach after an earthquake.','e7dc978e-03de-4261-bef0-ceb468cf40e9',0);
INSERT INTO "people__roles" VALUES(3,'2026-12-24T20:08:16+00:00','2026-12-24T20:08:16+00:00','confirmed','person',NULL,0,NULL,6,'emergency_contact',2,NULL,'421104b3-b8c3-4b75-8214-992859db0c60',0);
INSERT INTO "people__roles" VALUES(4,'2026-12-24T20:08:16+00:00','2026-12-24T20:08:16+00:00','confirmed','person',NULL,0,NULL,6,'key_holder',3,NULL,'5cf5795d-a9cd-4159-bf01-afd9103c4cd8',0);
INSERT INTO "people__roles" VALUES(5,'2026-12-24T20:08:16+00:00','2026-12-24T20:08:16+00:00','confirmed','person',NULL,0,NULL,7,'doctor',4,NULL,'2b754d3f-39a4-4b54-8d6c-dcb6e3fa9b22',0);
INSERT INTO "people__roles" VALUES(6,'2026-12-24T20:08:16+00:00','2026-12-24T20:08:16+00:00','confirmed','person',NULL,0,NULL,8,'pharmacist',5,NULL,'4d22a9da-21ed-41a8-80cd-11bf96f033f1',0);
INSERT INTO "people__roles" VALUES(7,'2026-12-24T20:08:16+00:00','2026-12-24T20:08:16+00:00','confirmed','person',NULL,0,NULL,13,'other',6,'Building manager','0a2fda9b-172b-4f5c-8f65-023958267dab',0);
INSERT INTO "people__roles" VALUES(8,'2026-12-24T20:08:16+00:00','2026-12-24T20:08:16+00:00','confirmed','person',NULL,0,NULL,10,'vet',7,NULL,'08ac3b05-a47d-4fd1-ae44-1c1398f45593',0);
INSERT INTO "people__roles" VALUES(9,'2026-12-24T20:08:16+00:00','2026-12-24T20:08:16+00:00','confirmed','person',NULL,0,NULL,12,'school',8,NULL,'8124e43b-ab31-4b2a-8aec-a78a09cb2fe2',0);
INSERT INTO "people__roles" VALUES(10,'2026-12-24T20:08:16+00:00','2026-12-24T20:08:16+00:00','confirmed','person',NULL,0,NULL,11,'workplace',9,NULL,'3f0e8a57-feaa-4dc4-8ffb-303620a83abb',0);
INSERT INTO "people__roles" VALUES(11,'2026-12-24T20:08:16+00:00','2026-12-24T20:08:16+00:00','confirmed','person',NULL,0,NULL,9,'dentist',10,NULL,'e4733dcd-d6b6-4a7c-ab98-6fc8617245d1',0);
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
INSERT INTO "person_visits__visits" VALUES(1,'2026-12-24T20:08:16+00:00','2026-12-24T20:08:16+00:00','confirmed','person',NULL,0,NULL,4,'2026-11-24','gp',7,'Routine check-up','2027-05-23','Ask about the next appointment date.','b8da16a7-a3ea-4c37-8b73-2a532c000835',0);
INSERT INTO "person_visits__visits" VALUES(2,'2026-12-24T20:08:16+00:00','2026-12-24T20:08:16+00:00','confirmed','person',NULL,0,NULL,4,'2026-12-18','optometrist',NULL,'Routine appointment',NULL,NULL,'985a9161-eaef-4c77-9b49-890ab12b5d82',0);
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
INSERT INTO "pet_feeding__servings" VALUES(1,'2026-12-24T20:08:16+00:00','2026-12-24T20:08:16+00:00','confirmed','person',NULL,0,NULL,1,'2026-12-23T08:00:00','bowl','Blue bowl','Example cat food',1.0,'pouch',NULL,NULL,'1423adbd-ae7a-453a-ac6e-0312b6e4670a',0);
INSERT INTO "pet_feeding__servings" VALUES(2,'2026-12-24T20:08:16+00:00','2026-12-24T20:08:16+00:00','confirmed','person',NULL,0,NULL,1,'2026-12-23T18:00:00','refill','Blue bowl','Example dry cat food',NULL,NULL,NULL,NULL,'2668fb18-c579-45d4-8ef7-b15c6eb10174',0);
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
CREATE TABLE pet_treatment_plan__doses (
    id INTEGER PRIMARY KEY,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    review_status TEXT NOT NULL DEFAULT 'confirmed',
    source TEXT NOT NULL DEFAULT 'person',
    batch_id INTEGER,
    edited_by_person INTEGER NOT NULL DEFAULT 0,
    deleted_at TEXT,
    pet INTEGER REFERENCES pets__pets(id) ON DELETE CASCADE,
    treatment INTEGER REFERENCES pets__treatments(id) ON DELETE CASCADE,
    given_at TEXT,
    given_by INTEGER REFERENCES people__people(id) ON DELETE RESTRICT,
    amount REAL,
    unit TEXT
, global_id TEXT, row_revision INTEGER NOT NULL DEFAULT 0);
CREATE TABLE pet_treatment_plan__marks (
    id INTEGER PRIMARY KEY,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    review_status TEXT NOT NULL DEFAULT 'confirmed',
    source TEXT NOT NULL DEFAULT 'person',
    batch_id INTEGER,
    edited_by_person INTEGER NOT NULL DEFAULT 0,
    deleted_at TEXT,
    plan INTEGER REFERENCES pet_treatment_plan__plans(id) ON DELETE CASCADE,
    planned_for TEXT,
    mark TEXT
, global_id TEXT, row_revision INTEGER NOT NULL DEFAULT 0);
CREATE TABLE pet_treatment_plan__plans (
    id INTEGER PRIMARY KEY,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    review_status TEXT NOT NULL DEFAULT 'confirmed',
    source TEXT NOT NULL DEFAULT 'person',
    batch_id INTEGER,
    edited_by_person INTEGER NOT NULL DEFAULT 0,
    deleted_at TEXT,
    pet INTEGER REFERENCES pets__pets(id) ON DELETE CASCADE,
    treatment INTEGER REFERENCES pets__treatments(id) ON DELETE CASCADE,
    times TEXT,
    days TEXT,
    starts TEXT,
    ends TEXT,
    amount REAL,
    unit TEXT,
    window_hours REAL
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
INSERT INTO "pets__given" VALUES(1,'2026-12-24T20:08:16+00:00','2026-12-24T20:08:16+00:00','confirmed','person',NULL,0,NULL,2,'2026-12-06',NULL,'d93d2705-84e9-4ffd-8cd9-c714e8acea74',0);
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
, weight_below REAL, weight_above REAL, weight_watch_unit TEXT, weight_watch_stopped TEXT, weight_target REAL, weight_percent REAL, global_id TEXT, row_revision INTEGER NOT NULL DEFAULT 0);
INSERT INTO "pets__pets" VALUES(1,'2026-12-24T20:08:16+00:00','2026-12-24T20:08:16+00:00','confirmed','person',NULL,1,NULL,'Luna','cat','Siamese mix','2018-02-14','985000000777888',3,10,'2026-12-19','Carrier is in the hall closet with the go-bags. Needs her kidney diet food.',NULL,NULL,'kg',NULL,NULL,NULL,'529f1cd9-37f4-4d03-bed1-e5acc8cae695',0);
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
INSERT INTO "pets__treatments" VALUES(1,'2026-12-24T20:08:16+00:00','2026-12-24T20:08:16+00:00','confirmed','person',NULL,0,NULL,1,'Kidney support tablets','medicine','Half a tablet twice a day with food',1,'2026-12-24','Prescription from Whisker Wellness Vet; refills take two days.','96fc3724-24a0-40bf-80b5-baaa63226aff',0);
INSERT INTO "pets__treatments" VALUES(2,'2026-12-24T20:08:16+00:00','2026-12-24T20:08:16+00:00','confirmed','person',NULL,0,NULL,1,'Flea drops','flea',NULL,30,'2027-01-05',NULL,'3298a747-6e22-40c9-9d81-e2475252578e',0);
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
INSERT INTO "pets__vet_visits" VALUES(1,'2026-12-24T20:08:16+00:00','2026-12-24T20:08:16+00:00','confirmed','person',NULL,0,NULL,1,'2026-11-24',10,'Weight loss and drinking more water',31000,'Early kidney disease. Started tablets and the kidney diet.','3ef458bc-66e6-427f-afe5-6f455a9d4f07',0);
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
INSERT INTO "pets__weigh_ins" VALUES(1,'2026-12-24T20:08:16+00:00','2026-12-24T20:08:16+00:00','confirmed','person',NULL,0,NULL,1,'2026-09-25',4.1,NULL,'kg','8fb40353-ec4a-4151-bf63-aa6c217dcc63',0);
INSERT INTO "pets__weigh_ins" VALUES(2,'2026-12-24T20:08:16+00:00','2026-12-24T20:08:16+00:00','confirmed','person',NULL,0,NULL,1,'2026-11-24',3.8,'Losing a little weight. Vet to recheck.','kg','e6b30bfb-a8f4-4b22-ac6f-1eff666043fb',0);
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
INSERT INTO "readiness__answers" VALUES(1,'2026-12-24T20:08:16+00:00','2026-12-24T20:08:16+00:00','confirmed','person',NULL,0,NULL,'power-medical-power','not_yet','2026-12-21','2027-01-20','Review Rosa''s equipment needs with the household.',NULL,NULL,'3e90cf99-6053-421a-91c2-faab8f791e26',0);
INSERT INTO "readiness__answers" VALUES(2,'2026-12-24T20:08:16+00:00','2026-12-24T20:08:16+00:00','confirmed','person',NULL,0,NULL,'leaving-go-bags','not_yet','2026-12-14','2027-01-13','Bags are by the apartment entry.',NULL,NULL,'3a417f2f-ed7a-46d4-af5f-0114d93371e4',0);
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
INSERT INTO "readiness__drill_runs" VALUES(1,'2026-12-24T20:08:16+00:00','2026-12-24T20:08:16+00:00','confirmed','person',NULL,0,NULL,'power-72-hours',1,'2026-12-19','2026-12-19','2027-06-22','practised','4501f2ad-17a2-487b-b8fd-7c3a3829b3e0',0);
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
INSERT INTO "routines__routines" VALUES(1,'2026-12-24T20:08:16+00:00','2026-12-24T20:08:16+00:00','confirmed','person',NULL,0,NULL,'Sort the recycling',1,5,1,'weeks','2026-12-11','2026-12-25','2026-12-18',0,NULL,'73a5a5c4-c4e6-4815-acde-3b93bf059959',0);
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
INSERT INTO "site_capabilities__capabilities" VALUES(1,'2026-12-24T20:08:16+00:00','2026-12-24T20:08:16+00:00','confirmed','person',NULL,0,NULL,'Drinking water','Water to drink if the taps stop.','essential',11,NULL,NULL,NULL,NULL,'f9bfaa2e-00fc-4501-8b23-060fdfcffc83',0);
INSERT INTO "site_capabilities__capabilities" VALUES(2,'2026-12-24T20:08:16+00:00','2026-12-24T20:08:16+00:00','confirmed','person',NULL,0,NULL,'Keeping in touch',NULL,NULL,NULL,NULL,NULL,NULL,NULL,'9ec45c37-87bf-472c-9bf4-5ef8c37eda14',0);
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
INSERT INTO "site_capabilities__followups" VALUES(1,'2026-12-24T20:08:16+00:00','2026-12-24T20:08:16+00:00','confirmed','person',NULL,0,NULL,NULL,1,'Look at the use-by dates on the water jugs',2,'2027-01-07','open',NULL,NULL,'1f5ae4e1-2e9e-4b9f-b9b8-c34778521f35',0);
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
INSERT INTO "site_capabilities__needs" VALUES(1,'2026-12-24T20:08:16+00:00','2026-12-24T20:08:16+00:00','confirmed','person',NULL,0,NULL,1,1,'first',NULL,'84cd6f55-e643-45c6-aa6a-ebc2933db8a9',0);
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
INSERT INTO "site_capabilities__scenarios" VALUES(1,'2026-12-24T20:08:16+00:00','2026-12-24T20:08:16+00:00','confirmed','person',NULL,0,NULL,'Power out for three days',3,1,NULL,'a0e12b40-d9d2-456f-be6f-c5a5e9c5ca4e',0);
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
INSERT INTO "site_capabilities__supports" VALUES(1,'2026-12-24T20:08:16+00:00','2026-12-24T20:08:16+00:00','confirmed','person',NULL,0,NULL,'Water jugs in the locker',1,1,'main',NULL,NULL,NULL,'d84b2561-9d93-4c54-8a28-a4c2e09ee7c3',0);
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
INSERT INTO "stock__connections" VALUES(1,'2026-12-24T20:08:16+00:00','2026-12-24T20:08:16+00:00','confirmed','person',NULL,0,NULL,2,NULL,'outside_door','The apartment door, to the shared stairs.',NULL,'b5fd4b93-3869-4006-82f7-0b1d818e1864',0);
INSERT INTO "stock__connections" VALUES(2,'2026-12-24T20:08:16+00:00','2026-12-24T20:08:16+00:00','confirmed','person',NULL,0,NULL,2,1,'opening',NULL,NULL,'606ae2d3-5b8e-4455-92cc-9af5b37fe45a',0);
INSERT INTO "stock__connections" VALUES(3,'2026-12-24T20:08:16+00:00','2026-12-24T20:08:16+00:00','confirmed','person',NULL,0,NULL,2,3,'door',NULL,NULL,'1b7891fe-9b05-4729-a8df-f808bf94e72f',0);
INSERT INTO "stock__connections" VALUES(4,'2026-12-24T20:08:16+00:00','2026-12-24T20:08:16+00:00','confirmed','person',NULL,0,NULL,2,9,'door',NULL,NULL,'8fdbc1f2-f288-4daf-b2b6-92b2148da17b',0);
INSERT INTO "stock__connections" VALUES(5,'2026-12-24T20:08:16+00:00','2026-12-24T20:08:16+00:00','confirmed','person',NULL,0,NULL,1,12,'outside_door','Sliding door.',NULL,'702bb0a3-fe56-4b80-aba7-653177b3d429',0);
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
INSERT INTO "stock__items" VALUES(1,'2026-12-24T20:08:16+00:00','2026-12-24T20:08:16+00:00','confirmed','person',NULL,0,NULL,'Water jugs (1 gallon)','water',22.7,'litres',30.0,NULL,'2027-04-23','Six jugs. A gallon is about 3.8 litres.',1,'4fd2a1bb-0b13-4c6f-aed3-586db7136194',0);
INSERT INTO "stock__items" VALUES(2,'2026-12-24T20:08:16+00:00','2026-12-24T20:08:16+00:00','confirmed','person',NULL,0,NULL,'Emergency water pouches','water',2.0,'litres',NULL,NULL,'2029-06-11','In the go-bags.',1,'8dea03b3-8af8-465f-843d-6c3fa309ca93',0);
INSERT INTO "stock__items" VALUES(3,'2026-12-24T20:08:16+00:00','2026-12-24T20:08:16+00:00','confirmed','person',NULL,0,NULL,'Earthquake go-bag','other',2.0,'bags',2.0,NULL,NULL,'Check twice a year: flashlight, radio, whistle, masks, cash, copies of IDs.',NULL,'72d4b968-9d16-47ac-b08b-3d1cedceabf7',0);
INSERT INTO "stock__items" VALUES(4,'2026-12-24T20:08:16+00:00','2026-12-24T20:08:16+00:00','confirmed','person',NULL,0,NULL,'Black beans','pantry',8.0,'cans',6.0,NULL,'2028-06-16',NULL,NULL,'84b9e067-fc43-44f3-921f-39d429773dfa',0);
INSERT INTO "stock__items" VALUES(5,'2026-12-24T20:08:16+00:00','2026-12-24T20:08:16+00:00','confirmed','person',NULL,0,NULL,'Rice','pantry',5.0,'lb',2.0,NULL,'2027-12-24',NULL,NULL,'712ea115-b299-47b2-9f04-0fbd8af07be4',0);
INSERT INTO "stock__items" VALUES(6,'2026-12-24T20:08:16+00:00','2026-12-24T20:08:16+00:00','confirmed','person',NULL,0,NULL,'Canned soup','pantry',2.0,'cans',6.0,NULL,'2028-01-28',NULL,NULL,'759ed670-57be-4bff-b24e-71c96fd4108e',0);
INSERT INTO "stock__items" VALUES(7,'2026-12-24T20:08:16+00:00','2026-12-24T20:08:16+00:00','confirmed','person',NULL,0,NULL,'Tortillas','pantry',1.0,'packs',1.0,NULL,'2026-12-28',NULL,NULL,'028b4c32-d732-4f50-b43d-17c7ea9fde35',0);
INSERT INTO "stock__items" VALUES(8,'2026-12-24T20:08:16+00:00','2026-12-24T20:08:16+00:00','confirmed','person',NULL,0,NULL,'Peanut butter','pantry',2.0,'jars',1.0,NULL,'2027-07-12',NULL,NULL,'61c7f662-4714-4d11-a03c-4fdddb28d68d',0);
INSERT INTO "stock__items" VALUES(9,'2026-12-24T20:08:16+00:00','2026-12-24T20:08:16+00:00','confirmed','person',NULL,0,NULL,'Prescription tablets (blister packs)','first_aid',20.0,'tablets',30.0,NULL,'2027-10-20','Refill at 30.',NULL,'e4db7a22-7901-4325-b7d8-9bb5fc86345e',0);
INSERT INTO "stock__items" VALUES(10,'2026-12-24T20:08:16+00:00','2026-12-24T20:08:16+00:00','confirmed','person',NULL,0,NULL,'Lisinopril 10 mg (Rosa)','first_aid',25.0,'tablets',14.0,NULL,'2027-09-30',NULL,NULL,'3b9fb1a0-c0e3-4a4a-be82-1020fd580002',0);
INSERT INTO "stock__items" VALUES(11,'2026-12-24T20:08:16+00:00','2026-12-24T20:08:16+00:00','confirmed','person',NULL,0,NULL,'Blood glucose test strips','first_aid',40.0,'strips',50.0,NULL,'2027-01-11',NULL,NULL,'aae0463d-c994-4637-beb2-479760776a84',0);
INSERT INTO "stock__items" VALUES(12,'2026-12-24T20:08:16+00:00','2026-12-24T20:08:16+00:00','confirmed','person',NULL,0,NULL,'First aid kit','first_aid',1.0,'kits',1.0,NULL,'2028-02-07',NULL,NULL,'b56c7cd3-5f1f-47fd-98e8-b4f763a5e719',0);
INSERT INTO "stock__items" VALUES(13,'2026-12-24T20:08:16+00:00','2026-12-24T20:08:16+00:00','confirmed','person',NULL,0,NULL,'N95 masks','first_aid',10.0,'masks',8.0,NULL,NULL,NULL,NULL,'cb379066-9938-429f-8f07-f60284718de6',0);
INSERT INTO "stock__items" VALUES(14,'2026-12-24T20:08:16+00:00','2026-12-24T20:08:16+00:00','confirmed','person',NULL,0,NULL,'Hand sanitizer','toiletries',1.0,'bottles',NULL,NULL,'2026-12-14',NULL,NULL,'19f303fb-2f0c-4d26-b931-b39251f3696b',0);
INSERT INTO "stock__items" VALUES(15,'2026-12-24T20:08:16+00:00','2026-12-24T20:08:16+00:00','confirmed','person',NULL,0,NULL,'Toilet paper','toiletries',24.0,'rolls',12.0,NULL,NULL,NULL,NULL,'a367c736-b32f-44ae-a8ae-4c52b290fe5e',0);
INSERT INTO "stock__items" VALUES(16,'2026-12-24T20:08:16+00:00','2026-12-24T20:08:16+00:00','confirmed','person',NULL,0,NULL,'Flashlights','power',4.0,'flashlights',4.0,NULL,NULL,NULL,NULL,'4448b46e-1607-4ac2-a119-8f84157632a8',0);
INSERT INTO "stock__items" VALUES(17,'2026-12-24T20:08:16+00:00','2026-12-24T20:08:16+00:00','confirmed','person',NULL,0,NULL,'D batteries','power',2.0,'batteries',6.0,NULL,NULL,NULL,NULL,'11139018-4246-4cbb-a0a0-57164c5f1e27',0);
INSERT INTO "stock__items" VALUES(18,'2026-12-24T20:08:16+00:00','2026-12-24T20:08:16+00:00','confirmed','person',NULL,0,NULL,'Portable power station','power',1.0,'units',1.0,NULL,NULL,'Keeps Rosa''s phone and a fan going. Charge monthly.',NULL,'f7bc1e3d-752a-405f-b79e-870d142ad9ba',0);
INSERT INTO "stock__items" VALUES(19,'2026-12-24T20:08:16+00:00','2026-12-24T20:08:16+00:00','confirmed','person',NULL,0,NULL,'Hand-crank radio','power',1.0,'radios',1.0,NULL,NULL,NULL,NULL,'129e07ae-f9b3-4ac3-9403-232b36f7dde8',0);
INSERT INTO "stock__items" VALUES(20,'2026-12-24T20:08:16+00:00','2026-12-24T20:08:16+00:00','confirmed','person',NULL,0,NULL,'Cat food (Luna)','pet',4.0,'cans',12.0,NULL,'2027-10-20',NULL,NULL,'e77b5c52-c3ee-47e8-ad5b-44edec6787e5',0);
INSERT INTO "stock__items" VALUES(21,'2026-12-24T20:08:16+00:00','2026-12-24T20:08:16+00:00','confirmed','person',NULL,0,NULL,'Cat litter','pet',10.0,'lb',5.0,NULL,NULL,NULL,NULL,'ed2022fe-0a9a-486d-8039-7c33bea1036a',0);
INSERT INTO "stock__items" VALUES(22,'2026-12-24T20:08:16+00:00','2026-12-24T20:08:16+00:00','confirmed','person',NULL,0,NULL,'Furniture straps','hardware',2.0,'packs',NULL,NULL,NULL,'For the bookcase and the TV. Fit before the next quake season.',NULL,'c1cbb228-7309-4ee1-bcd9-10e782fcff61',0);
INSERT INTO "stock__items" VALUES(23,'2026-12-24T20:08:16+00:00','2026-12-24T20:08:16+00:00','confirmed','person',NULL,0,NULL,'Adjustable wrench','tools',1.0,'wrenches',1.0,NULL,NULL,'For the gas shut-off. Kept with the go-bags.',NULL,'3a1227af-f84c-4469-b126-bf426cc86ce4',0);
INSERT INTO "stock__items" VALUES(24,'2026-12-24T20:08:16+00:00','2026-12-24T20:08:16+00:00','confirmed','person',NULL,0,NULL,'Bleach','cleaning',1.0,'bottles',1.0,NULL,NULL,NULL,NULL,'c0b70808-d467-4e2d-a297-9055fb261b0b',0);
INSERT INTO "stock__items" VALUES(25,'2026-12-24T20:08:16+00:00','2026-12-24T20:08:16+00:00','confirmed','person',NULL,0,NULL,'Car emergency kit','tools',1.0,'kits',NULL,NULL,NULL,'Jumper cables, a flashlight, a warning triangle and a blanket.',NULL,'7d96d9b8-35ce-4118-93fe-009fbfc5adee',0);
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
INSERT INTO "stock__lots" VALUES(1,'2026-12-24T20:08:16+00:00','2026-12-24T20:08:16+00:00','confirmed','person',NULL,1,NULL,1,22.7,'2027-04-23',11,NULL,'litres','06a52e31-3117-48a9-bfae-7ae370e205f3',0);
INSERT INTO "stock__lots" VALUES(2,'2026-12-24T20:08:16+00:00','2026-12-24T20:08:16+00:00','confirmed','person',NULL,0,NULL,2,2.0,'2029-06-11',7,NULL,'litres','ef8781ca-d91e-458d-9cc3-9450620c90c5',0);
INSERT INTO "stock__lots" VALUES(3,'2026-12-24T20:08:16+00:00','2026-12-24T20:08:16+00:00','confirmed','person',NULL,0,NULL,3,2.0,NULL,7,NULL,'bags','3d4d734b-3e64-46a7-8641-754197dbb389',0);
INSERT INTO "stock__lots" VALUES(4,'2026-12-24T20:08:16+00:00','2026-12-24T20:08:16+00:00','confirmed','person',NULL,0,NULL,4,8.0,'2028-06-16',6,NULL,'cans','7772cce4-5bd8-4e57-96ef-bb2d50c2813c',0);
INSERT INTO "stock__lots" VALUES(5,'2026-12-24T20:08:16+00:00','2026-12-24T20:08:16+00:00','confirmed','person',NULL,0,NULL,5,5.0,'2027-12-24',6,NULL,'lb','2092a66d-b8ad-4ca0-8193-d0e225a01dd5',0);
INSERT INTO "stock__lots" VALUES(6,'2026-12-24T20:08:16+00:00','2026-12-24T20:08:16+00:00','confirmed','person',NULL,1,NULL,6,2.0,'2028-01-28',6,NULL,'cans','a1a5b66a-2151-4ab8-86e3-ebacd76ec82b',0);
INSERT INTO "stock__lots" VALUES(7,'2026-12-24T20:08:16+00:00','2026-12-24T20:08:16+00:00','confirmed','person',NULL,1,NULL,7,1.0,'2026-12-28',6,NULL,'packs','e3fffd1d-aba2-478d-af75-a1d63a1ae0b9',0);
INSERT INTO "stock__lots" VALUES(8,'2026-12-24T20:08:16+00:00','2026-12-24T20:08:16+00:00','confirmed','person',NULL,0,NULL,8,2.0,'2027-07-12',6,NULL,'jars','2eeaaaa6-7352-47d0-a1e5-b248c1d818c6',0);
INSERT INTO "stock__lots" VALUES(9,'2026-12-24T20:08:16+00:00','2026-12-24T20:08:16+00:00','confirmed','person',NULL,1,NULL,9,20.0,'2027-10-20',6,NULL,'tablets','61327185-f3e7-4a26-a171-62fe3ea28b2d',0);
INSERT INTO "stock__lots" VALUES(10,'2026-12-24T20:08:16+00:00','2026-12-24T20:08:16+00:00','confirmed','person',NULL,0,NULL,10,25.0,'2027-09-30',6,NULL,'tablets','635ce7a5-748a-4e59-a568-08af654b8bee',0);
INSERT INTO "stock__lots" VALUES(11,'2026-12-24T20:08:16+00:00','2026-12-24T20:08:16+00:00','confirmed','person',NULL,0,NULL,11,40.0,'2027-01-11',9,NULL,'strips','125ef924-10c3-4ec9-bb5c-98c277775e27',0);
INSERT INTO "stock__lots" VALUES(12,'2026-12-24T20:08:16+00:00','2026-12-24T20:08:16+00:00','confirmed','person',NULL,0,NULL,12,1.0,'2028-02-07',7,NULL,'kits','c7195fe8-3a81-49cd-9e55-b7d2050eac3a',0);
INSERT INTO "stock__lots" VALUES(13,'2026-12-24T20:08:16+00:00','2026-12-24T20:08:16+00:00','confirmed','person',NULL,0,NULL,13,10.0,NULL,7,NULL,'masks','8cc5169e-5705-49c3-90b9-e883937e3f1b',0);
INSERT INTO "stock__lots" VALUES(14,'2026-12-24T20:08:16+00:00','2026-12-24T20:08:16+00:00','confirmed','person',NULL,0,NULL,14,1.0,'2026-12-14',9,NULL,'bottles','10372e7a-867b-4a5b-8514-2958c801c2d9',0);
INSERT INTO "stock__lots" VALUES(15,'2026-12-24T20:08:16+00:00','2026-12-24T20:08:16+00:00','confirmed','person',NULL,0,NULL,15,24.0,NULL,11,NULL,'rolls','fa20e5ae-d9fa-4635-83c8-33819de6c4f5',0);
INSERT INTO "stock__lots" VALUES(16,'2026-12-24T20:08:16+00:00','2026-12-24T20:08:16+00:00','confirmed','person',NULL,0,NULL,16,4.0,NULL,8,NULL,'flashlights','e11cb073-833c-4d2b-9acc-46b4716bd9c4',0);
INSERT INTO "stock__lots" VALUES(17,'2026-12-24T20:08:16+00:00','2026-12-24T20:08:16+00:00','confirmed','person',NULL,0,NULL,17,2.0,NULL,7,NULL,'batteries','80b9d352-5d9f-4e68-8f7a-d9665050a36d',0);
INSERT INTO "stock__lots" VALUES(18,'2026-12-24T20:08:16+00:00','2026-12-24T20:08:16+00:00','confirmed','person',NULL,0,NULL,18,1.0,NULL,7,NULL,'units','6cc16565-f336-4374-b9b2-7074d9c999fc',0);
INSERT INTO "stock__lots" VALUES(19,'2026-12-24T20:08:16+00:00','2026-12-24T20:08:16+00:00','confirmed','person',NULL,0,NULL,19,1.0,NULL,7,NULL,'radios','6ae356e7-534d-40ac-8d8c-8d82724c343b',0);
INSERT INTO "stock__lots" VALUES(20,'2026-12-24T20:08:16+00:00','2026-12-24T20:08:16+00:00','confirmed','person',NULL,1,NULL,20,4.0,'2027-10-20',6,NULL,'cans','10eb017c-ca6d-4e94-aaed-10a0e8132ed0',0);
INSERT INTO "stock__lots" VALUES(21,'2026-12-24T20:08:16+00:00','2026-12-24T20:08:16+00:00','confirmed','person',NULL,0,NULL,21,10.0,NULL,11,NULL,'lb','8ea22a60-1181-49e5-a8d2-c1b5cf0798d2',0);
INSERT INTO "stock__lots" VALUES(22,'2026-12-24T20:08:16+00:00','2026-12-24T20:08:16+00:00','confirmed','person',NULL,0,NULL,22,2.0,NULL,11,NULL,'packs','2ebb23d1-e195-402b-a74c-2c0722997a7c',0);
INSERT INTO "stock__lots" VALUES(23,'2026-12-24T20:08:16+00:00','2026-12-24T20:08:16+00:00','confirmed','person',NULL,0,NULL,23,1.0,NULL,7,NULL,'wrenches','5b464b0a-62d6-4eb7-8792-33f13fc955b0',0);
INSERT INTO "stock__lots" VALUES(24,'2026-12-24T20:08:16+00:00','2026-12-24T20:08:16+00:00','confirmed','person',NULL,0,NULL,24,1.0,NULL,9,NULL,'bottles','cc7435f8-8a24-413d-8580-e4a0d551a18d',0);
INSERT INTO "stock__lots" VALUES(25,'2026-12-24T20:08:16+00:00','2026-12-24T20:08:16+00:00','confirmed','person',NULL,0,NULL,25,1.0,NULL,10,NULL,'kits','867bfc69-9118-460b-bdc4-2683e4e09ba2',0);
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
INSERT INTO "stock__movements" VALUES(1,'2026-12-24T20:08:16+00:00','2026-12-24T20:08:16+00:00','confirmed','person',NULL,0,NULL,1,'bought',7.6,'2026-12-04','Two more jugs.',1,NULL,NULL,258,'total',258,'USD','litres','b673eb81-7da1-4702-8344-2323da44269c',0);
INSERT INTO "stock__movements" VALUES(2,'2026-12-24T20:08:16+00:00','2026-12-24T20:08:16+00:00','confirmed','person',NULL,0,NULL,9,'bought',60.0,'2026-11-29','Monthly refill from Bayview Pharmacy.',9,NULL,NULL,NULL,NULL,NULL,NULL,'tablets','6c080b1c-f12c-43c1-8ee4-29f176663f82',0);
INSERT INTO "stock__movements" VALUES(3,'2026-12-24T20:08:16+00:00','2026-12-24T20:08:16+00:00','confirmed','person',NULL,0,NULL,9,'used',40.0,'2026-12-19','Topped up the pill organiser.',9,NULL,NULL,NULL,NULL,NULL,NULL,'tablets','b7bb1293-49a0-45de-ab4c-5b107fcb1827',0);
INSERT INTO "stock__movements" VALUES(4,'2026-12-24T20:08:16+00:00','2026-12-24T20:08:16+00:00','confirmed','person',NULL,0,NULL,6,'used',4.0,'2026-12-21',NULL,6,NULL,NULL,NULL,NULL,NULL,NULL,'cans','30ad8465-7c32-42d8-8040-c792bd242a2c',0);
INSERT INTO "stock__movements" VALUES(5,'2026-12-24T20:08:16+00:00','2026-12-24T20:08:16+00:00','confirmed','person',NULL,0,NULL,20,'used',8.0,'2026-12-22',NULL,20,NULL,NULL,NULL,NULL,NULL,NULL,'cans','71bef604-bea9-4080-8058-fd2f99434888',0);
INSERT INTO "stock__movements" VALUES(6,'2026-12-24T20:08:16+00:00','2026-12-24T20:08:16+00:00','confirmed','person',NULL,0,NULL,7,'bought',1.0,'2026-12-23','Weekly shop.',7,NULL,NULL,349,'total',349,'USD','packs','2e5cef37-2892-4f76-9880-e8611be50909',0);
CREATE TABLE stock__orders (
    id INTEGER PRIMARY KEY,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    review_status TEXT NOT NULL DEFAULT 'confirmed',
    source TEXT NOT NULL DEFAULT 'person',
    batch_id INTEGER,
    edited_by_person INTEGER NOT NULL DEFAULT 0,
    deleted_at TEXT,
    item INTEGER REFERENCES stock__items(id) ON DELETE CASCADE,
    amount REAL,
    unit TEXT,
    expected_on TEXT,
    supplier TEXT,
    cost INTEGER,
    currency TEXT,
    notes TEXT,
    status TEXT,
    received_on TEXT,
    stock_in INTEGER REFERENCES stock__movements(id) ON DELETE SET NULL
, global_id TEXT, row_revision INTEGER NOT NULL DEFAULT 0);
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
INSERT INTO "stock__places" VALUES(1,'2026-12-24T20:08:16+00:00','2026-12-24T20:08:16+00:00','confirmed','person',NULL,0,NULL,'Kitchen',NULL,NULL,NULL,NULL,NULL,'5a2286d6-e199-450e-a81d-d15416ca6557',0);
INSERT INTO "stock__places" VALUES(2,'2026-12-24T20:08:16+00:00','2026-12-24T20:08:16+00:00','confirmed','person',NULL,0,NULL,'Hallway',NULL,NULL,NULL,NULL,NULL,'a6f947f5-cce9-4cb6-929e-b3b04560ce5c',0);
INSERT INTO "stock__places" VALUES(3,'2026-12-24T20:08:16+00:00','2026-12-24T20:08:16+00:00','confirmed','person',NULL,0,NULL,'Main bedroom',NULL,NULL,NULL,NULL,NULL,'39f854eb-b279-49de-8506-2499e1f12361',0);
INSERT INTO "stock__places" VALUES(4,'2026-12-24T20:08:16+00:00','2026-12-24T20:08:16+00:00','confirmed','person',NULL,0,NULL,'Car',NULL,NULL,NULL,NULL,NULL,'658d6e1d-8ef5-4b4a-a67d-7239a30bccee',0);
INSERT INTO "stock__places" VALUES(5,'2026-12-24T20:08:16+00:00','2026-12-24T20:08:16+00:00','confirmed','person',NULL,0,NULL,'Basement',NULL,NULL,NULL,NULL,NULL,'8af0e891-e6de-4bee-ba01-c5a8bc153726',0);
INSERT INTO "stock__places" VALUES(6,'2026-12-24T20:08:16+00:00','2026-12-24T20:08:16+00:00','confirmed','person',NULL,0,NULL,'Kitchen cabinets',NULL,1,NULL,NULL,NULL,'8d9c2703-12b6-4562-adb6-4d4d06cefa7d',0);
INSERT INTO "stock__places" VALUES(7,'2026-12-24T20:08:16+00:00','2026-12-24T20:08:16+00:00','confirmed','person',NULL,0,NULL,'Hall closet','Earthquake go-bags live here, by the front door.',2,NULL,NULL,NULL,'00ca9fc7-6b8f-4b87-afc5-4361d5b38876',0);
INSERT INTO "stock__places" VALUES(8,'2026-12-24T20:08:16+00:00','2026-12-24T20:08:16+00:00','confirmed','person',NULL,0,NULL,'Under the bed','Shoes and a flashlight under every bed.',3,NULL,NULL,NULL,'f7218092-809d-425a-8d11-88f258af188d',0);
INSERT INTO "stock__places" VALUES(9,'2026-12-24T20:08:16+00:00','2026-12-24T20:08:16+00:00','confirmed','person',NULL,0,NULL,'Bathroom',NULL,NULL,NULL,NULL,NULL,'ae2b846d-d91c-4a7a-a026-23e1a3785c2a',0);
INSERT INTO "stock__places" VALUES(10,'2026-12-24T20:08:16+00:00','2026-12-24T20:08:16+00:00','confirmed','person',NULL,0,NULL,'Car trunk',NULL,4,NULL,NULL,NULL,'42479857-bc4b-49f6-9bb1-35f08d4d569c',0);
INSERT INTO "stock__places" VALUES(11,'2026-12-24T20:08:16+00:00','2026-12-24T20:08:16+00:00','confirmed','person',NULL,0,NULL,'Storage locker','Basement locker 12.',5,NULL,NULL,NULL,'a839604e-b0cb-430c-9a68-9013ea1cb76d',0);
INSERT INTO "stock__places" VALUES(12,'2026-12-24T20:08:16+00:00','2026-12-24T20:08:16+00:00','confirmed','person',NULL,0,NULL,'Balcony','The sunny side, off the kitchen.',NULL,NULL,NULL,NULL,'71b1a2eb-e746-4831-b748-d1296b5025ab',0);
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
CREATE TABLE utilities__readings (
    id INTEGER PRIMARY KEY,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    review_status TEXT NOT NULL DEFAULT 'confirmed',
    source TEXT NOT NULL DEFAULT 'person',
    batch_id INTEGER,
    edited_by_person INTEGER NOT NULL DEFAULT 0,
    deleted_at TEXT,
    service INTEGER REFERENCES utilities__services(id) ON DELETE RESTRICT,
    read_on TEXT,
    reading REAL,
    unit TEXT,
    notes TEXT
, global_id TEXT, row_revision INTEGER NOT NULL DEFAULT 0);
INSERT INTO "utilities__readings" VALUES(1,'2026-12-24T20:08:16+00:00','2026-12-24T20:08:16+00:00','confirmed','person',NULL,0,NULL,1,'2026-08-26',18044.0,'kwh',NULL,'ffe811fa-3bf8-47e4-8e94-599649db45ab',0);
INSERT INTO "utilities__readings" VALUES(2,'2026-12-24T20:08:16+00:00','2026-12-24T20:08:16+00:00','confirmed','person',NULL,0,NULL,1,'2026-09-25',18310.7,'kwh',NULL,'ac16da4f-0a09-490b-bf48-74d1961ea016',0);
INSERT INTO "utilities__readings" VALUES(3,'2026-12-24T20:08:16+00:00','2026-12-24T20:08:16+00:00','confirmed','person',NULL,0,NULL,1,'2026-10-25',18562.9,'kwh',NULL,'561c647b-7459-45d9-a8a8-ac65bd5cc064',0);
INSERT INTO "utilities__readings" VALUES(4,'2026-12-24T20:08:16+00:00','2026-12-24T20:08:16+00:00','confirmed','person',NULL,0,NULL,1,'2026-11-24',18821.3,'kwh',NULL,'8746bf69-005c-4f30-96bb-040da3ce4e12',0);
INSERT INTO "utilities__readings" VALUES(5,'2026-12-24T20:08:16+00:00','2026-12-24T20:08:16+00:00','confirmed','person',NULL,0,NULL,1,'2026-12-19',19034.8,'kwh',NULL,'487a2ad8-4d84-4c75-b0ff-47a6f4f07bf8',0);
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
INSERT INTO "utilities__services" VALUES(1,'2026-12-24T20:08:16+00:00','2026-12-24T20:08:16+00:00','confirmed','person',NULL,0,NULL,'Apartment electricity','electricity',15,16,NULL,1,NULL,'••••0102','74621084-6754-4a61-97f5-ef676acce2cd',0);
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
INSERT INTO "vehicle_running__estimates" VALUES(1,'2026-12-24T20:08:16+00:00','2026-12-24T20:08:16+00:00','confirmed','person',NULL,0,NULL,1,'independent',NULL,'2026-12-23',19000,NULL,NULL,NULL,'ff5037b5-e819-44f6-b421-aa3e60942131',0);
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
INSERT INTO "vehicle_running__readings" VALUES(1,'2026-12-24T20:08:16+00:00','2026-12-24T20:08:16+00:00','confirmed','person',NULL,0,NULL,1,'2026-12-23T08:30:00',62100,'mi',NULL,'7e66645a-67fe-4020-b949-eec4d12c2b4f',0);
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
INSERT INTO "vehicles__insurance" VALUES(1,'2026-12-24T20:08:16+00:00','2026-12-24T20:08:16+00:00','confirmed','person',NULL,0,NULL,1,'Auto insurance','2027-01-15',NULL,'24e7683f-d0c6-4b44-8874-9fa3995e3775',0);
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
INSERT INTO "vehicles__services" VALUES(1,'2026-12-24T20:08:16+00:00','2026-12-24T20:08:16+00:00','confirmed','person',NULL,0,NULL,1,'Oil change and inspection','2026-09-15','2027-03-09',NULL,'c1827e89-6723-4558-a1aa-93be5bee9013',0);
CREATE TABLE vehicles__services_done (
    id INTEGER PRIMARY KEY,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    review_status TEXT NOT NULL DEFAULT 'confirmed',
    source TEXT NOT NULL DEFAULT 'person',
    batch_id INTEGER,
    edited_by_person INTEGER NOT NULL DEFAULT 0,
    deleted_at TEXT,
    service INTEGER REFERENCES vehicles__services(id) ON DELETE CASCADE,
    done_on TEXT,
    notes TEXT,
    due_by TEXT
, global_id TEXT, row_revision INTEGER NOT NULL DEFAULT 0);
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
INSERT INTO "vehicles__vehicles" VALUES(1,'2026-12-24T20:08:16+00:00','2026-12-24T20:08:16+00:00','confirmed','person',NULL,0,NULL,'Household car','DEMO-US-001','2027-04-23',14,NULL,25,'Parked in the building''s lot. Carlos and Maria both drive it.','edee8129-c671-479a-84ba-00986d41dc4f',0);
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
CREATE INDEX core__sync_consents__pairing__idx ON core__sync_consents(pairing_id, id);
CREATE UNIQUE INDEX core__users__person__idx ON core__users(people_global_id) WHERE people_global_id IS NOT NULL;
CREATE VIEW core__helpers AS
    SELECT id, key_id, slug, name, access, modules, created_at, last_used_at, revoked_at, rotated_at, key_pending_at,
           key_generation, health_yes_at, access_hints_yes_at,
           CASE WHEN every_list = 1 THEN NULL ELSE
               (SELECT json_group_array(list_name) FROM
                   (SELECT list_name FROM core__connection_lists WHERE connection_id = c.id ORDER BY list_name))
           END AS lists
    FROM core__connections c WHERE kind = 'program';
CREATE TRIGGER core__helpers__update INSTEAD OF UPDATE ON core__helpers BEGIN
    SELECT RAISE(ABORT, 'Change a connection''s lists through the program.') WHERE NEW.lists IS NOT OLD.lists;
    UPDATE core__connections SET key_id = NEW.key_id, slug = NEW.slug, name = NEW.name, access = NEW.access,
        modules = NEW.modules, last_used_at = NEW.last_used_at, revoked_at = NEW.revoked_at,
        rotated_at = NEW.rotated_at, key_pending_at = NEW.key_pending_at, key_generation = NEW.key_generation,
        health_yes_at = NEW.health_yes_at, access_hints_yes_at = NEW.access_hints_yes_at WHERE id = OLD.id;
END;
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
CREATE INDEX stock__orders__item__idx ON stock__orders(item);
CREATE INDEX stock__orders__expected_on__idx ON stock__orders(expected_on);
CREATE INDEX stock__orders__received_on__idx ON stock__orders(received_on);
CREATE INDEX stock__orders__stock_in__idx ON stock__orders(stock_in);
CREATE INDEX vehicles__vehicles__registration_due__idx ON vehicles__vehicles(registration_due);
CREATE INDEX vehicles__vehicles__roadside_contact__idx ON vehicles__vehicles(roadside_contact);
CREATE INDEX vehicles__vehicles__parked_at__idx ON vehicles__vehicles(parked_at);
CREATE INDEX vehicles__vehicles__emergency_kit__idx ON vehicles__vehicles(emergency_kit);
CREATE INDEX vehicles__insurance__vehicle__idx ON vehicles__insurance(vehicle);
CREATE INDEX vehicles__insurance__renew_by__idx ON vehicles__insurance(renew_by);
CREATE INDEX vehicles__services__vehicle__idx ON vehicles__services(vehicle);
CREATE INDEX vehicles__services__last_done__idx ON vehicles__services(last_done);
CREATE INDEX vehicles__services__next_due__idx ON vehicles__services(next_due);
CREATE INDEX vehicles__services_done__service__idx ON vehicles__services_done(service);
CREATE INDEX vehicles__services_done__done_on__idx ON vehicles__services_done(done_on);
CREATE INDEX vehicles__services_done__due_by__idx ON vehicles__services_done(due_by);
CREATE INDEX bills_insurance__commitments__provider__idx ON bills_insurance__commitments(provider);
CREATE INDEX bills_insurance__commitments__next_due__idx ON bills_insurance__commitments(next_due);
CREATE INDEX bills_insurance__commitments__vehicle__idx ON bills_insurance__commitments(vehicle);
CREATE INDEX bills_insurance__commitments__place__idx ON bills_insurance__commitments(place);
CREATE INDEX bills_insurance__commitments__set_aside_from__idx ON bills_insurance__commitments(set_aside_from);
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
CREATE INDEX garden__jobs__who_does_it__idx ON garden__jobs(who_does_it);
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
CREATE INDEX home_care__work_done__due_by__idx ON home_care__work_done(due_by);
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
CREATE INDEX medical__kit_checks__due_by__idx ON medical__kit_checks(due_by);
CREATE INDEX medicine_doses__doses__recipient__idx ON medicine_doses__doses(recipient);
CREATE INDEX medicine_doses__doses__medication__idx ON medicine_doses__doses(medication);
CREATE INDEX medicine_doses__doses__given_at__idx ON medicine_doses__doses(given_at);
CREATE INDEX medicine_doses__doses__given_by__idx ON medicine_doses__doses(given_by);
CREATE INDEX medicine_plan__plans__person__idx ON medicine_plan__plans(person);
CREATE INDEX medicine_plan__plans__medication__idx ON medicine_plan__plans(medication);
CREATE INDEX medicine_plan__plans__starts__idx ON medicine_plan__plans(starts);
CREATE INDEX medicine_plan__plans__ends__idx ON medicine_plan__plans(ends);
CREATE INDEX medicine_plan__marks__plan__idx ON medicine_plan__marks(plan);
CREATE INDEX medicine_plan__marks__planned_for__idx ON medicine_plan__marks(planned_for);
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
CREATE INDEX pet_treatment_plan__doses__pet__idx ON pet_treatment_plan__doses(pet);
CREATE INDEX pet_treatment_plan__doses__treatment__idx ON pet_treatment_plan__doses(treatment);
CREATE INDEX pet_treatment_plan__doses__given_at__idx ON pet_treatment_plan__doses(given_at);
CREATE INDEX pet_treatment_plan__doses__given_by__idx ON pet_treatment_plan__doses(given_by);
CREATE INDEX pet_treatment_plan__plans__pet__idx ON pet_treatment_plan__plans(pet);
CREATE INDEX pet_treatment_plan__plans__treatment__idx ON pet_treatment_plan__plans(treatment);
CREATE INDEX pet_treatment_plan__plans__starts__idx ON pet_treatment_plan__plans(starts);
CREATE INDEX pet_treatment_plan__plans__ends__idx ON pet_treatment_plan__plans(ends);
CREATE INDEX pet_treatment_plan__marks__plan__idx ON pet_treatment_plan__marks(plan);
CREATE INDEX pet_treatment_plan__marks__planned_for__idx ON pet_treatment_plan__marks(planned_for);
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
CREATE INDEX utilities__readings__service__idx ON utilities__readings(service);
CREATE INDEX utilities__readings__read_on__idx ON utilities__readings(read_on);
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
CREATE UNIQUE INDEX stock__orders__global_id__idx ON stock__orders(global_id);
CREATE UNIQUE INDEX stock__connections__global_id__idx ON stock__connections(global_id);
CREATE UNIQUE INDEX vehicles__vehicles__global_id__idx ON vehicles__vehicles(global_id);
CREATE UNIQUE INDEX vehicles__insurance__global_id__idx ON vehicles__insurance(global_id);
CREATE UNIQUE INDEX vehicles__services__global_id__idx ON vehicles__services(global_id);
CREATE UNIQUE INDEX vehicles__services_done__global_id__idx ON vehicles__services_done(global_id);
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
CREATE UNIQUE INDEX medicine_plan__marks__global_id__idx ON medicine_plan__marks(global_id);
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
CREATE UNIQUE INDEX pet_treatment_plan__doses__global_id__idx ON pet_treatment_plan__doses(global_id);
CREATE UNIQUE INDEX pet_treatment_plan__plans__global_id__idx ON pet_treatment_plan__plans(global_id);
CREATE UNIQUE INDEX pet_treatment_plan__marks__global_id__idx ON pet_treatment_plan__marks(global_id);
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
CREATE UNIQUE INDEX utilities__readings__global_id__idx ON utilities__readings(global_id);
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
COMMIT;
PRAGMA user_version = 31;
