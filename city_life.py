"""Open World 2.12.0 city life update.

Places to live and work on the map, stores at the mall and in town, restaurants, bars and clubs,
the airport, train station and bus station, concerts and the movie theater, bank deposits and
withdrawals of any amount, a bank card with a fingerprint PIN, more college majors with jobs for
every degree, job interviews (4 multiple-choice questions, 3 right to be hired), the journal's
8 end-of-day questions, and texting other players.

Copyright (C) 2026 Carol Weeks and Joshua Hildebrand. AGPL-3.0.
No GTK here, so the rules can be tested and shared with the phone and Windows version.
"""

import json
import os
import random
import time

VERSION = "2.13.0"

# ---------------------------------------------------------------------------
# More college majors. Each lesson: [fact, question, right answer, wrong, wrong].
# ---------------------------------------------------------------------------
MAJORS = [
    {"id": "medicine", "name": "Medicine", "degree": "Doctor of Medicine", "professor": "Dr. Abernathy",
     "courses": [
         {"name": "Medicine 101: Human Anatomy", "lessons": [
             ["The heart has four chambers: two atria on top and two ventricles below.",
              "How many chambers does the human heart have?", "Four", "Two", "Six"],
             ["The femur, the thigh bone, is the longest bone in the human body.",
              "Which is the longest bone in the body?", "The femur, in the thigh", "The skull", "The smallest toe bone"],
             ["The skin is the largest organ of the body. It protects us from germs and helps control temperature.",
              "What is the largest organ of the body?", "The skin", "The liver", "The heart"]]},
         {"name": "Medicine 210: Physiology and Vital Signs", "lessons": [
             ["A normal resting heart rate for an adult is about 60 to 100 beats per minute.",
              "What is a normal resting heart rate for an adult?", "About 60 to 100 beats per minute", "About 10 beats per minute", "About 300 beats per minute"],
             ["Normal body temperature is about 98.6 degrees Fahrenheit, or 37 degrees Celsius.",
              "What is normal body temperature?", "About 98.6 degrees Fahrenheit", "About 80 degrees Fahrenheit", "About 110 degrees Fahrenheit"],
             ["Red blood cells carry oxygen from the lungs to the rest of the body.",
              "What do red blood cells carry?", "Oxygen", "Sound", "Bone"]]},
         {"name": "Medicine 330: Patient Care and Ethics", "lessons": [
             ["Informed consent means the patient understands a treatment and agrees to it before it starts.",
              "What is informed consent?", "The patient understands and agrees before treatment", "The doctor decides alone", "Treatment with no questions"],
             ["Doctors keep patient information private. In the United States, the HIPAA law protects it.",
              "Which law protects patient privacy in the United States?", "HIPAA", "The speed limit", "The tax code"],
             ["Washing hands between patients is the single best way to stop germs spreading in a hospital.",
              "What is the best way to stop germs spreading between patients?", "Washing hands", "Turning up the heat", "Opening every window"]]},
     ]},
    {"id": "dental", "name": "Dental Hygiene", "degree": "Bachelor of Science in Dental Hygiene", "professor": "Dr. Lindqvist",
     "courses": [
         {"name": "Dental 101: Teeth and Gums", "lessons": [
             ["Adults usually have 32 teeth, including the four wisdom teeth.",
              "How many teeth does an adult usually have?", "32", "20", "50"],
             ["Enamel, the outer layer of a tooth, is the hardest substance in the human body.",
              "What is the hardest substance in the human body?", "Tooth enamel", "Hair", "Cartilage"],
             ["Children have 20 baby teeth, which fall out to make room for adult teeth.",
              "How many baby teeth do children have?", "20", "32", "10"]]},
         {"name": "Dental 150: Cleanings and Prevention", "lessons": [
             ["Plaque is a sticky film of bacteria. If it is not brushed away, it hardens into tartar.",
              "What does plaque harden into?", "Tartar", "Enamel", "Sugar"],
             ["Fluoride makes enamel stronger and helps prevent cavities.",
              "What does fluoride do for teeth?", "It strengthens enamel and helps prevent cavities", "It turns teeth white overnight", "It removes teeth"],
             ["Dentists suggest brushing twice a day for two minutes and flossing once a day.",
              "How long should you brush each time?", "Two minutes", "Ten seconds", "Half an hour"]]},
         {"name": "Dental 220: Patient Comfort and Safety", "lessons": [
             ["Gingivitis is early gum disease. Red, puffy gums that bleed when brushed are a sign of it.",
              "What can bleeding, puffy gums be a sign of?", "Gingivitis, early gum disease", "Strong teeth", "A broken jaw"],
             ["Dental tools are cleaned in an autoclave, which kills germs with hot steam under pressure.",
              "What machine sterilizes dental tools with steam?", "An autoclave", "A blender", "A toaster"],
             ["Telling a nervous patient what you are about to do, step by step, helps them feel calm.",
              "How can you help a nervous dental patient?", "Explain each step before you do it", "Work in silence and hurry", "Tell them it will hurt"]]},
     ]},
    {"id": "hospitality", "name": "Hospitality and Restaurant Management", "degree": "Bachelor of Science in Hospitality Management",
     "professor": "Professor Moreau",
     "courses": [
         {"name": "Hospitality 101: Guest Service", "lessons": [
             ["Great guest service means greeting people warmly, listening, and solving problems quickly.",
              "What is the heart of great guest service?", "Greeting warmly, listening and solving problems", "Ignoring complaints", "Rushing every guest"],
             ["When a guest complains, listen fully, apologize, and offer a fix.",
              "What should you do first when a guest complains?", "Listen fully", "Argue", "Walk away"],
             ["Repeat customers are worth a lot. Remembering a regular's name builds loyalty.",
              "What builds loyalty with regular guests?", "Remembering their name and preferences", "Raising their prices", "Seating them last"]]},
         {"name": "Hospitality 210: Restaurant Operations", "lessons": [
             ["Food cost percent is the cost of ingredients divided by the menu price. Many restaurants aim for about 30 percent.",
              "What food cost percent do many restaurants aim for?", "About 30 percent", "About 95 percent", "About 1 percent"],
             ["First in, first out, called FIFO, means using older stock before newer stock so nothing spoils.",
              "What does FIFO mean in a kitchen?", "First in, first out", "Fry it fast, okay", "Freeze in February only"],
             ["The front of house is the dining room. The back of house is the kitchen.",
              "What is the back of house?", "The kitchen", "The parking lot", "The dining room"]]},
         {"name": "Hospitality 320: Hotels and Events", "lessons": [
             ["Occupancy rate is the share of hotel rooms that are filled on a night.",
              "What is a hotel's occupancy rate?", "The share of rooms that are filled", "The number of staff", "The price of breakfast"],
             ["An event plan lists the date, venue, budget, guest count and a timeline.",
              "What does an event plan list?", "Date, venue, budget, guests and timeline", "Only the music", "Only the dessert"],
             ["Serving alcohol responsibly means checking ID and never serving someone who is already drunk.",
              "What does serving alcohol responsibly mean?", "Checking ID and not serving drunk guests", "Serving anyone who asks", "Pouring doubles for free"]]},
     ]},
    {"id": "fashion", "name": "Fashion and Retail Merchandising", "degree": "Bachelor of Science in Fashion Merchandising",
     "professor": "Professor Okonkwo",
     "courses": [
         {"name": "Fashion 101: Textiles", "lessons": [
             ["Cotton is a natural fiber from a plant. It is soft and breathable.",
              "Where does cotton come from?", "A plant", "A sheep", "Oil"],
             ["Wool comes from sheep and keeps you warm even when it is a little damp.",
              "Which fiber comes from sheep?", "Wool", "Polyester", "Linen"],
             ["Polyester is a synthetic fiber made from plastic. It dries fast and resists wrinkles.",
              "What is polyester made from?", "Plastic", "Tree bark", "Silk worms"]]},
         {"name": "Retail 150: Merchandising and Displays", "lessons": [
             ["Visual merchandising is arranging products and displays so shoppers notice them.",
              "What is visual merchandising?", "Arranging products and displays to catch shoppers' eyes", "Counting cash", "Cleaning the floors"],
             ["Items placed at eye level sell best, so stores put popular items there.",
              "Where do items usually sell best on a shelf?", "At eye level", "On the floor", "Behind the counter"],
             ["Markup is the amount added to an item's cost to set its price.",
              "What is markup?", "The amount added to cost to set the price", "A sale sticker", "A broken item"]]},
         {"name": "Retail 240: Store Management", "lessons": [
             ["Inventory is all the goods a store has in stock.",
              "What is inventory?", "All the goods a store has in stock", "The store's music", "The parking lot"],
             ["Shrink is inventory lost to theft, damage or mistakes.",
              "What is shrink in retail?", "Inventory lost to theft, damage or mistakes", "Clothes getting smaller", "A discount"],
             ["Seasonal planning means ordering coats before winter and swimsuits before summer.",
              "When should a store order winter coats?", "Before winter starts", "In the middle of summer only", "Never"]]},
     ]},
    {"id": "aviation", "name": "Aviation", "degree": "Bachelor of Science in Aviation", "professor": "Captain Haruka Ito",
     "courses": [
         {"name": "Aviation 101: How Airplanes Fly", "lessons": [
             ["Four forces act on an airplane: lift, weight, thrust and drag.",
              "Which four forces act on an airplane?", "Lift, weight, thrust and drag", "Wind, rain, snow and sun", "Speed, color, size and noise"],
             ["Wings make lift because air flows faster over the curved top, lowering the pressure above the wing.",
              "What does a wing make to hold a plane up?", "Lift", "Drag", "Smoke"],
             ["Planes take off into the wind, because the headwind gives more lift at a lower ground speed.",
              "Why do planes take off into the wind?", "It gives more lift at a lower ground speed", "It is quieter", "It saves paint"]]},
         {"name": "Aviation 150: Weather and Navigation", "lessons": [
             ["A runway number is its compass heading divided by ten. Runway 27 points west, at 270 degrees.",
              "Runway 27 points about which way?", "West, 270 degrees", "North, 0 degrees", "East, 90 degrees"],
             ["Thunderstorms bring strong winds, hail and lightning, so pilots fly around them.",
              "What should pilots do about thunderstorms?", "Fly around them", "Fly straight through", "Land on top of them"],
             ["Pilots and controllers use the phonetic alphabet: Alpha, Bravo, Charlie, and so on.",
              "In the phonetic alphabet, what word stands for the letter B?", "Bravo", "Banana", "Boston"]]},
         {"name": "Aviation 220: Air Traffic and Safety", "lessons": [
             ["Air traffic controllers keep planes safely apart and give permission to take off and land.",
              "What do air traffic controllers do?", "Keep planes apart and clear them to take off and land", "Sell tickets", "Load the bags"],
             ["Pilots use a checklist before every flight, even if they have flown thousands of times.",
              "When do pilots use a checklist?", "Before every flight", "Only on the first flight", "Never"],
             ["Mayday, said three times, is the radio call for a life-threatening emergency.",
              "Which radio call means a life-threatening emergency?", "Mayday", "Roger", "Over and out"]]},
     ]},
    {"id": "film", "name": "Film and Media Arts", "degree": "Bachelor of Fine Arts in Film and Media", "professor": "Professor Delacroix",
     "courses": [
         {"name": "Film 101: Storytelling", "lessons": [
             ["Most stories have three acts: the setup, the conflict, and the resolution.",
              "What are the three acts of a story?", "Setup, conflict and resolution", "Morning, noon and night", "Red, green and blue"],
             ["A screenplay is the written script of a film, with scenes, actions and dialogue.",
              "What is a screenplay?", "The written script of a film", "A movie ticket", "A camera lens"],
             ["The protagonist is the main character. The antagonist works against them.",
              "Who is the protagonist?", "The main character", "The camera operator", "The villain's pet"]]},
         {"name": "Film 150: Camera and Sound", "lessons": [
             ["A close-up shows a face or small detail and helps us feel the character's emotion.",
              "What does a close-up show?", "A face or a small detail", "A whole city", "The sky only"],
             ["Movies are usually shot at 24 frames per second.",
              "How many frames per second are most movies shot at?", "24", "2", "500"],
             ["Foley artists record everyday sounds, like footsteps and doors, to match what is on screen.",
              "What do Foley artists do?", "Record everyday sounds to match the picture", "Sell popcorn", "Write reviews"]]},
         {"name": "Film 230: Editing and Accessible Media", "lessons": [
             ["Editing chooses and joins shots to tell the story with good rhythm.",
              "What does a film editor do?", "Chooses and joins shots to tell the story", "Builds the sets", "Drives the actors"],
             ["Audio description narrates what is happening on screen for people who are blind or have low vision.",
              "What is audio description?", "Narration of what happens on screen for blind viewers", "A loud soundtrack", "A movie review"],
             ["Captions show the dialogue and important sounds as text for people who are deaf or hard of hearing.",
              "What do captions show?", "Dialogue and important sounds as text", "Only the title", "The ticket price"]]},
     ]},
    {"id": "sports", "name": "Sports Science", "degree": "Bachelor of Science in Sports Science", "professor": "Coach Ramirez",
     "courses": [
         {"name": "Sports Science 101: Exercise Basics", "lessons": [
             ["Adults should aim for about 150 minutes of moderate exercise each week.",
              "About how much moderate exercise should adults get each week?", "About 150 minutes", "About 5 minutes", "About 50 hours"],
             ["A warm-up raises your heart rate slowly and gets muscles ready, which helps prevent injury.",
              "Why warm up before exercise?", "To get muscles ready and help prevent injury", "To get tired faster", "It has no purpose"],
             ["Cardio exercise, like brisk walking or swimming, makes the heart and lungs stronger.",
              "What does cardio exercise strengthen?", "The heart and lungs", "Only the hair", "The teeth"]]},
         {"name": "Sports Science 150: Nutrition and Recovery", "lessons": [
             ["Protein helps repair and build muscles after exercise.",
              "Which nutrient helps repair muscles?", "Protein", "Salt", "Caffeine"],
             ["Drinking water before, during and after exercise prevents dehydration.",
              "How do you prevent dehydration during exercise?", "Drink water before, during and after", "Drink nothing", "Only eat candy"],
             ["Muscles grow stronger during rest, so rest days are part of training.",
              "When do muscles grow stronger?", "During rest after training", "Only while lifting", "Never"]]},
         {"name": "Sports Science 220: Coaching", "lessons": [
             ["Good coaches give specific praise, like saying exactly what the player did well.",
              "What kind of praise do good coaches give?", "Specific praise about what went well", "No praise at all", "Only yelling"],
             ["RICE stands for rest, ice, compression and elevation, a first step for a sprain.",
              "What does RICE stand for?", "Rest, ice, compression, elevation", "Run, ignore, carry on, exercise", "Red, ice, cold, easy"],
             ["Adaptive sports, like goalball and beep baseball, let blind and low-vision athletes compete.",
              "Which sport was made for blind and low-vision athletes?", "Goalball", "Darts", "Ping pong"]]},
     ]},
]

# ---------------------------------------------------------------------------
# Job categories shown on the Jobs tab, and the new jobs for each category.
# ---------------------------------------------------------------------------
JOB_CATEGORIES = [
    ("all", "All jobs"), ("school", "Schools"), ("hospital", "Hospital"), ("doctor", "Doctor's and dentist's offices"),
    ("mall", "Mall and stores"), ("food", "Restaurants, bars and clubs"), ("travel", "Airport, train and bus"),
    ("fun", "Movies and concerts"), ("office", "Bank, office and tech"), ("trades", "Trucking, farm and trades"),
    ("care", "Animals, counseling and community"),
]


def _role(rid, title, employer, pay, cat, field, desc, tasks, degree=None, sound="footstep"):
    r = {"id": rid, "title": title, "employer": employer, "pay": pay, "category": cat, "field": field,
         "sound": sound, "tasks": tasks}
    r["desc"] = (f"{desc} {'$' + format(pay, ',')} per shift. "
                 + (f"Requires {degree}." if degree else "No degree needed."))
    if degree:
        r["degree"] = degree
    return r


ROLES = [
    # Schools
    _role("teacher_aide", "Teacher's Aide", "Maple Ridge Elementary School", 175, "school", "school",
          "Help the teacher with reading groups and recess.",
          ["You read with a small group and helped a student sound out new words.",
           "You set up the art table and walked the class to the library."], sound="class_book"),
    _role("school_bus_driver", "School Bus Driver", "Maple Ridge School District", 210, "school", "driving",
          "Drive students safely to school and home again.",
          ["You drove the morning route and every student buckled up.",
           "You waited with your flashing stop arm out while children crossed."], sound="air_brake"),
    _role("school_custodian", "School Custodian", "Sunvale Middle School", 180, "school", "general",
          "Keep the school clean, safe and warm.",
          ["You mopped the hallways and fixed a squeaky classroom door.",
           "You set up the gym for the school concert."], sound="trash_bin"),
    _role("school_nurse", "School Nurse", "Lakeshore High School", 600, "school", "medical",
          "Care for sick and hurt students and keep health records.",
          ["You bandaged a scraped knee and called a parent about a fever.",
           "You checked students' vision and updated allergy plans."], degree="Bachelor of Science in Nursing", sound="vitamins"),
    _role("principal", "School Principal", "Lakeshore High School", 820, "school", "school",
          "Lead the teachers and keep the school running well.",
          ["You led a staff meeting and visited three classrooms.",
           "You greeted families at the door and planned the science fair."], degree="Bachelor of Arts in Education", sound="class_bell"),
    _role("preschool_teacher", "Preschool Teacher", "Little Sprouts Preschool", 560, "school", "school",
          "Teach colors, letters, sharing and songs to little ones.",
          ["You sang the alphabet song and practiced sharing at playtime.",
           "You read a picture book and helped everyone paint."], degree="Bachelor of Arts in Education", sound="life_playground"),
    # Hospital
    _role("hospital_receptionist", "Hospital Front Desk Clerk", "Maple Ridge General Hospital", 180, "hospital", "office",
          "Check patients in and answer the phone.",
          ["You checked in forty patients and gave clear directions to the wards.",
           "You answered calls and scheduled follow-up visits."], sound="computer_on"),
    _role("paramedic", "Paramedic", "Maple Ridge Ambulance Service", 420, "hospital", "medical",
          "Answer 911 calls and care for patients on the way to the hospital.",
          ["You answered a 911 call and kept a patient calm on the way to the ER.",
           "You checked the ambulance supplies and practiced CPR with your partner."], sound="siren"),
    _role("er_doctor", "Emergency Room Doctor", "Maple Ridge General Hospital", 1400, "hospital", "medical",
          "Treat injuries and sudden illness in the emergency room.",
          ["You set a broken arm and stitched a cut hand.",
           "You treated a child with a high fever and sent them home healthy."], degree="Doctor of Medicine", sound="siren"),
    _role("surgeon", "Surgeon", "Maple Ridge General Hospital", 1800, "hospital", "medical",
          "Perform operations to fix injuries and illness.",
          ["You removed an inflamed appendix and the patient woke up well.",
           "You repaired a torn knee ligament for a soccer player."], degree="Doctor of Medicine", sound="sink_faucet"),
    # Doctor's and dentist's offices
    _role("medical_receptionist", "Medical Office Receptionist", "Cedar Falls Family Doctors", 175, "doctor", "office",
          "Greet patients, book visits and handle insurance cards.",
          ["You booked appointments and reminded patients to bring their insurance cards.",
           "You greeted every patient and kept the waiting room calm."], sound="computer_on"),
    _role("medical_assistant", "Medical Assistant", "Cedar Falls Family Doctors", 260, "doctor", "medical",
          "Take vital signs and get patients ready for the doctor.",
          ["You took blood pressure and temperature for twenty patients.",
           "You updated charts and cleaned the exam rooms."], sound="vitamins"),
    _role("family_doctor", "Family Doctor", "Cedar Falls Family Doctors", 1250, "doctor", "medical",
          "Care for whole families with checkups and treatment.",
          ["You did yearly checkups and reminded patients about flu shots.",
           "You treated a sore throat and talked with a patient about healthy eating."], degree="Doctor of Medicine", sound="page_turn"),
    _role("pediatrician", "Pediatrician", "Sunvale Children's Clinic", 1200, "doctor", "medical",
          "Care for babies, children and teens.",
          ["You checked a newborn's growth and answered the parents' questions.",
           "You gave vaccines with stickers for brave kids."], degree="Doctor of Medicine", sound="life_playground"),
    _role("dental_assistant", "Dental Assistant", "Bright Smile Dental", 240, "doctor", "dental",
          "Hand tools to the dentist and help patients feel comfortable.",
          ["You set up trays and took X-rays for the dentist.",
           "You sterilized the tools and helped a nervous patient relax."], sound="sink_faucet"),
    _role("dental_hygienist", "Dental Hygienist", "Bright Smile Dental", 640, "doctor", "dental",
          "Clean teeth and teach patients to care for their smile.",
          ["You cleaned teeth for eight patients and taught good flossing.",
           "You found early gingivitis and made a care plan with the patient."], degree="Bachelor of Science in Dental Hygiene", sound="sink_faucet"),
    _role("oral_health_educator", "Community Oral Health Educator", "Maple Ridge Health Department", 580, "doctor", "dental",
          "Teach schools and families how to keep teeth healthy.",
          ["You gave toothbrushes and a brushing lesson at the elementary school.",
           "You ran a free dental check day at the town plaza."], degree="Bachelor of Science in Dental Hygiene", sound="class_book"),
    # Mall and stores
    _role("sales_associate", "Retail Sales Associate", "Open World Mall", 170, "mall", "retail",
          "Help shoppers, fold clothes and run the register.",
          ["You helped a shopper find the right size and rang up a big sale.",
           "You folded a mountain of sweaters and greeted every customer."], sound="shopping_bag"),
    _role("tech_specialist", "Tech Store Specialist", "Circuit Grove Electronics", 230, "mall", "tech",
          "Help customers choose phones, computers and headphones.",
          ["You set up a new phone for a customer and moved all their photos.",
           "You explained screen readers and magnifiers to a shopper."], sound="computer_on"),
    _role("jeweler", "Jewelry Counter Associate", "Gilded Hour Jewelers", 220, "mall", "retail",
          "Show rings and watches and size them for customers.",
          ["You sized an engagement ring and cleaned a customer's necklace.",
           "You helped a nervous customer pick an anniversary gift."], sound="keys_jingle"),
    _role("bookseller", "Bookseller", "Paper Lantern Books", 170, "mall", "retail",
          "Recommend books and shelve new arrivals.",
          ["You recommended a mystery and set up the new audiobook display.",
           "You read a picture book at children's story hour."], sound="page_turn"),
    _role("toy_store_clerk", "Toy Store Clerk", "Toy Treehouse", 165, "mall", "retail",
          "Demo toys and help families find the perfect gift.",
          ["You demonstrated a talking robot and wrapped a birthday present.",
           "You helped a grandpa pick a game his grandchild will love."], sound="shopping_bag"),
    _role("store_manager", "Store Manager", "Open World Mall", 700, "mall", "retail",
          "Run a store: schedules, stock, sales goals and customer care.",
          ["You built next week's schedule and the store beat its sales goal.",
           "You counted the inventory and trained two new associates."], degree="Bachelor of Science in Fashion Merchandising", sound="computer_on"),
    _role("visual_merchandiser", "Visual Merchandiser", "Thread & Thimble Fashion", 620, "mall", "retail",
          "Design store windows and displays that make shoppers stop.",
          ["You dressed the mannequins for the winter window.",
           "You moved the best sellers to eye level and sales went up."], degree="Bachelor of Science in Fashion Merchandising", sound="get_dressed"),
    _role("fashion_buyer", "Fashion Buyer", "Thread & Thimble Fashion", 680, "mall", "retail",
          "Choose which clothes the store will sell next season.",
          ["You ordered next season's coats and swimsuits.",
           "You met a designer and chose six new styles for the store."], degree="Bachelor of Science in Fashion Merchandising", sound="page_turn"),
    _role("personal_trainer", "Personal Trainer", "Peak Performance Sports", 560, "mall", "sports",
          "Build safe workout plans for clients.",
          ["You built a strength plan and cheered a client through their first push-up.",
           "You taught a safe warm-up and stretched with your clients."], degree="Bachelor of Science in Sports Science", sound="footstep"),
    # Restaurants, bars and clubs
    _role("server", "Restaurant Server", "Saffron and Sage", 160, "food", "food",
          "Take orders, serve food and keep guests happy.",
          ["You served a table of eight and they left a big tip.",
           "You remembered every allergy and every order was right."], sound="dishes"),
    _role("host", "Restaurant Host", "Copper Kettle Diner", 150, "food", "food",
          "Greet guests, manage the wait list and seat tables.",
          ["You greeted a busy dinner crowd and kept the wait list moving.",
           "You seated a birthday party and brought out the candle."], sound="door_open"),
    _role("line_cook", "Line Cook", "Bayou Lantern Kitchen", 190, "food", "food",
          "Cook dishes fast and safely on the restaurant line.",
          ["You cooked forty plates during the dinner rush without a mistake.",
           "You prepped vegetables and kept your station spotless."], sound="dishes"),
    _role("bartender", "Bartender", "The Brass Owl Tavern", 200, "food", "bar",
          "Mix drinks, check IDs and keep the bar friendly and safe.",
          ["You mixed mocktails and cocktails and checked every ID.",
           "You called a taxi for a guest who should not drive."], sound="glass_clink"),
    _role("club_dj", "Club DJ", "Neon Lighthouse Dance Club", 260, "food", "music",
          "Play music and keep the dance floor full.",
          ["You mixed a two-hour set and the dance floor never emptied.",
           "You took requests and played a birthday song."], sound="club_music"),
    _role("restaurant_manager", "Restaurant General Manager", "Saffron and Sage", 720, "food", "hospitality",
          "Run a restaurant: staff, food costs and happy guests.",
          ["You balanced the food costs and trained a new server.",
           "You handled a complaint kindly and the guests promised to return."], degree="Bachelor of Science in Hospitality Management", sound="restaurant"),
    _role("hotel_manager", "Hotel Manager", "Harbor Point Grand Hotel", 760, "food", "hospitality",
          "Run a hotel's front desk, rooms and guest service.",
          ["You checked in a wedding party and every room was ready.",
           "You raised the hotel's occupancy for the holiday weekend."], degree="Bachelor of Science in Hospitality Management", sound="door_open"),
    _role("event_planner", "Event Planner", "Starlight Events", 640, "food", "hospitality",
          "Plan weddings, parties and big events.",
          ["You planned a wedding timeline down to the minute.",
           "You booked a band and a caterer for a company party."], degree="Bachelor of Science in Hospitality Management", sound="wedding_bells"),
    # Airport, train and bus
    _role("baggage_handler", "Airport Baggage Handler", "Open World International Airport", 200, "travel", "transport",
          "Load and unload bags safely on airplanes.",
          ["You loaded two hundred bags and none were lost.",
           "You drove the baggage cart through a rainy afternoon."], sound="airport"),
    _role("ticket_agent", "Airline Ticket Agent", "Open World International Airport", 190, "travel", "transport",
          "Check in passengers, print boarding passes and check bags.",
          ["You checked in a full flight and helped a family switch seats.",
           "You arranged wheelchair help for a passenger."], sound="airport"),
    _role("flight_attendant", "Flight Attendant", "Open World Air", 330, "travel", "aviation",
          "Keep passengers safe and comfortable in the air.",
          ["You gave the safety briefing and served drinks on a smooth flight.",
           "You helped a nervous flyer stay calm during some bumps."], sound="plane_cruise"),
    _role("airline_pilot", "Airline Pilot", "Open World Air", 1300, "travel", "aviation",
          "Fly passenger jets between Open World cities.",
          ["You flew a full jet to Ocean Bay and landed smoothly.",
           "You ran the preflight checklist and took off into the wind."], degree="Bachelor of Science in Aviation", sound="plane_takeoff"),
    _role("air_traffic_controller", "Air Traffic Controller", "Open World International Airport", 1150, "travel", "aviation",
          "Keep airplanes safely apart and clear them to land.",
          ["You guided forty planes in and out without a single delay.",
           "You moved a flight around a thunderstorm."], degree="Bachelor of Science in Aviation", sound="airport"),
    _role("train_conductor", "Train Conductor", "Open World Rail", 300, "travel", "transport",
          "Check tickets and keep the train on time and safe.",
          ["You checked tickets and called out every station.",
           "You helped a passenger with a guide dog find a seat."], sound="train"),
    _role("city_bus_driver", "City Bus Driver", "Open World Transit", 240, "travel", "driving",
          "Drive a city bus route and help riders.",
          ["You drove your route on time and announced every stop.",
           "You lowered the ramp for a rider using a wheelchair."], sound="bus"),
    # Movies and concerts
    _role("usher", "Movie Theater Usher", "Starlight Cinema 12", 150, "fun", "entertainment",
          "Tear tickets, guide guests to seats and clean the theater.",
          ["You guided guests to their seats with a flashlight and swept the popcorn.",
           "You handed out audio description headsets."], sound="popcorn"),
    _role("concessions", "Concession Stand Worker", "Starlight Cinema 12", 150, "fun", "food",
          "Pop popcorn and serve snacks and drinks.",
          ["You popped twenty batches of popcorn for the big premiere.",
           "You served snacks fast so nobody missed the start."], sound="popcorn"),
    _role("stagehand", "Concert Stagehand", "Riverside Amphitheater", 220, "fun", "entertainment",
          "Build the stage, move gear and keep the show safe.",
          ["You set up the lights and taped down every cable.",
           "You loaded the band's gear into the truck after the show."], sound="build_hammer"),
    _role("film_editor", "Film Editor", "Ironport Film Studios", 720, "fun", "film",
          "Cut scenes together to tell the story.",
          ["You edited the big chase scene and it felt exciting.",
           "You fixed the timing so the jokes landed."], degree="Bachelor of Fine Arts in Film and Media", sound="computer_on"),
    _role("video_producer", "Video Producer", "Ironport Film Studios", 680, "fun", "film",
          "Plan shoots, hire crews and keep films on budget.",
          ["You planned a three-day shoot and booked every location.",
           "You added captions and audio description to a finished film."], degree="Bachelor of Fine Arts in Film and Media", sound="computer_on"),
    _role("concert_promoter", "Concert Promoter", "Riverside Amphitheater", 620, "fun", "music",
          "Book artists and sell out concerts.",
          ["You booked a touring band and sold every ticket.",
           "You planned the stage times for a summer festival."], degree="Bachelor of Music", sound="concert_crowd"),
    # Bank, office and tech
    _role("bank_teller", "Bank Teller", "Municipal Bank", 190, "office", "bank",
          "Help customers deposit, withdraw and open accounts.",
          ["You counted cash perfectly and opened a savings account for a teen.",
           "You helped a customer set up their new bank card fingerprint PIN."], sound="bank_atm"),
    _role("loan_officer", "Loan Officer", "Municipal Bank", 700, "office", "bank",
          "Help people borrow money for homes, cars and businesses.",
          ["You approved a first home loan for a young family.",
           "You explained credit scores to a new customer."], degree="Bachelor of Business Administration", sound="page_turn"),
    _role("it_support", "IT Support Specialist", "Granite City Tech Hub", 640, "office", "tech",
          "Fix computers, networks and accounts for a big office.",
          ["You fixed a broken network switch and reset ten passwords.",
           "You set up a screen reader on a new employee's laptop."], degree="Bachelor of Science in Computer Science", sound="computer_on"),
    # Sports and community
    _role("athletic_coach", "Athletic Coach", "Lakeshore High School", 600, "school", "sports",
          "Coach teams, plan practices and keep athletes healthy.",
          ["You ran practice drills and taught good sportsmanship.",
           "You iced a sprained ankle and the player was back next week."], degree="Bachelor of Science in Sports Science", sound="life_playground"),
    _role("physical_therapy_aide", "Physical Therapy Aide", "Maple Ridge General Hospital", 520, "hospital", "sports",
          "Help patients do their exercises after injuries.",
          ["You walked a patient through knee exercises after surgery.",
           "You set up the therapy room and counted reps with a stroke survivor."], degree="Bachelor of Science in Sports Science", sound="footstep"),
]

# Fields of the jobs that came before 2.12.0, for their interview questions.
OLD_ROLE_FIELDS = {
    "courier": "driving", "clerk": "retail", "freight": "driving", "elem_teacher": "school",
    "special_ed_teacher": "school", "accountant": "bank", "marketing_manager": "office", "registered_nurse": "medical",
    "er_nurse": "medical", "software_dev": "tech", "police_detective": "justice", "court_paralegal": "justice",
    "cashier": "retail", "barista": "food", "farmhand": "farm", "transporter": "medical", "lunch_cook": "food",
    "shelter_helper": "animal", "librarian_aide": "school", "lifeguard": "sports", "farm_manager": "farm",
    "extension_agent": "farm", "restaurant_chef": "food", "pastry_chef": "food", "music_teacher": "music",
    "studio_engineer": "music", "vet_technician": "animal", "shelter_manager": "animal", "school_counselor": "psychology",
    "mental_health_counselor": "psychology", "civil_engineer": "engineering", "traffic_engineer": "engineering",
}
OLD_ROLE_CATEGORIES = {
    "courier": "trades", "clerk": "mall", "freight": "trades", "elem_teacher": "school", "special_ed_teacher": "school",
    "accountant": "office", "marketing_manager": "office", "registered_nurse": "hospital", "er_nurse": "hospital",
    "software_dev": "office", "police_detective": "care", "court_paralegal": "office", "cashier": "mall",
    "barista": "food", "farmhand": "trades", "transporter": "hospital", "lunch_cook": "school", "shelter_helper": "care",
    "librarian_aide": "care", "lifeguard": "care", "farm_manager": "trades", "extension_agent": "trades",
    "restaurant_chef": "food", "pastry_chef": "food", "music_teacher": "school", "studio_engineer": "fun",
    "vet_technician": "care", "shelter_manager": "care", "school_counselor": "school",
    "mental_health_counselor": "hospital", "civil_engineer": "trades", "traffic_engineer": "office",
}

# ---------------------------------------------------------------------------
# Job interview questions. Each: [question, right answer, wrong, wrong, wrong].
# ---------------------------------------------------------------------------
INTERVIEW = {
    "general": [
        ["Your shift starts at 9. When should you arrive?", "A few minutes early, ready to work", "At 9:30", "Whenever you wake up", "Only if you feel like it"],
        ["A coworker is struggling with a heavy task. What do you do?", "Offer to help", "Laugh at them", "Hide in the break room", "Tell the boss they are lazy"],
        ["You made a mistake at work. What is the best thing to do?", "Tell your supervisor and help fix it", "Hide it", "Blame a coworker", "Quit on the spot"],
        ["What should you wear to a job interview?", "Clean, neat clothes that fit the job", "Pajamas", "Muddy boots", "A costume"],
        ["Why do workplaces have safety rules?", "To keep everyone from getting hurt", "To slow work down", "For decoration", "No reason"],
        ["You cannot come to work because you are sick. What do you do?", "Call your supervisor before your shift", "Just do not show up", "Send a friend in your place", "Post it online only"],
    ],
    "school": [
        ["A student is being picked on at recess. What do you do?", "Step in kindly and tell the teacher or principal", "Ignore it", "Join in", "Wait until it stops on its own"],
        ["What is an IEP?", "A written learning plan for a student with a disability", "A type of school bus", "A lunch menu", "A sports trophy"],
        ["A child says they feel sick. What is your first step?", "Take them to the school nurse", "Tell them to stop complaining", "Send them outside to play", "Give them candy"],
        ["How do you help a student who is stuck on a problem?", "Ask questions and guide them to the answer", "Do it for them every time", "Tell them they cannot do it", "Move on without them"],
        ["During a fire drill, what should students do?", "Line up calmly and follow the teacher outside", "Run back for their backpacks", "Hide under desks", "Keep working"],
        ["What is the best way to keep parents informed?", "Regular, friendly notes or calls about progress", "Never talk to them", "Only call when something goes wrong", "Post grades on the wall"],
    ],
    "medical": [
        ["Why should you wash your hands between patients?", "To stop germs from spreading", "To keep your hands warm", "It is not needed", "To save time"],
        ["What does CPR stand for?", "Cardiopulmonary resuscitation", "Care for people resting", "Call police right away", "Check pulse rapidly"],
        ["A patient asks about another patient's illness. What do you say?", "That information is private", "Tell them everything", "Guess", "Post it online"],
        ["What is a normal adult resting heart rate?", "About 60 to 100 beats per minute", "About 10 beats per minute", "About 250 beats per minute", "Zero"],
        ["What is the first thing to check at an emergency scene?", "That the scene is safe", "Your phone", "The weather forecast", "Who is to blame"],
        ["A patient is scared before a procedure. What do you do?", "Explain each step calmly and answer questions", "Tell them to be quiet", "Rush through it", "Leave the room"],
    ],
    "dental": [
        ["How long should a person brush their teeth?", "Two minutes, twice a day", "Ten seconds once a week", "An hour a day", "Only before the dentist"],
        ["What does fluoride do?", "Strengthens enamel and helps prevent cavities", "Stains teeth", "Removes fillings", "Nothing"],
        ["What is plaque?", "A sticky film of bacteria on teeth", "A type of filling", "A tooth brush", "A mouthwash"],
        ["How are dental tools cleaned between patients?", "Sterilized, often in an autoclave", "Rinsed with cold water only", "Wiped on a towel", "Not cleaned"],
        ["What can bleeding gums be a sign of?", "Gingivitis, early gum disease", "Very healthy gums", "Eating apples", "Strong enamel"],
    ],
    "retail": [
        ["A customer cannot find their size. What do you do?", "Check the back stock or offer to order it", "Say no and walk away", "Tell them to look online", "Ignore them"],
        ["A customer wants to return an item. What do you do first?", "Check the store's return policy and the receipt", "Refuse right away", "Give cash without checking", "Hide the item"],
        ["What does 'restocking' mean?", "Putting new items on the shelves", "Closing the store", "Raising prices", "Counting customers"],
        ["You see someone put an item in their bag without paying. What is safest?", "Tell your manager or security; do not chase them", "Tackle them", "Yell across the store", "Ignore it forever"],
        ["A shopper is angry about a long line. What do you say?", "I am sorry for the wait, I will help you as fast as I can", "That is not my problem", "Go somewhere else", "Nothing"],
        ["How do you count back change correctly?", "Count up from the price to the amount paid", "Guess", "Give back whatever is in your hand", "Let the customer take it"],
    ],
    "tech": [
        ["A customer forgot their password. What is the safe fix?", "Help them reset it after checking it is really them", "Tell them someone else's", "Write it on a sticky note on the screen", "Turn off all security"],
        ["What is a screen reader?", "Software that reads the screen aloud for blind users", "A magnifying glass", "A paper newspaper", "A game controller"],
        ["What is the first thing to try when a computer freezes?", "Save your work if you can, then restart it", "Hit it", "Pour water on it", "Throw it away"],
        ["Why make regular backups?", "So files are safe if a device fails", "To make the computer slower", "To fill up space", "No reason"],
        ["An email asks for your bank password. What is it most likely?", "A phishing scam", "A gift", "Your bank's normal request", "A birthday card"],
    ],
    "food": [
        ["What is the food danger zone?", "Between 40 and 140 degrees Fahrenheit", "Above 400 degrees", "Below freezing", "Room with no windows"],
        ["A guest says they have a peanut allergy. What do you do?", "Tell the kitchen and make sure nothing touches peanuts", "Ignore it", "Pick the peanuts off", "Tell them to eat elsewhere"],
        ["Why use a separate cutting board for raw meat?", "To prevent cross-contamination", "To look fancy", "To cook faster", "No reason"],
        ["How long should you scrub your hands with soap?", "At least 20 seconds", "Two seconds", "Ten minutes", "You do not need soap"],
        ["A guest's food is wrong. What do you do?", "Apologize and get the right dish quickly", "Argue with the guest", "Tell them to eat it anyway", "Charge them double"],
        ["Which goes in the fridge to stay safe?", "Raw chicken", "A bag of rice", "A can of soup that is unopened", "Bread crumbs"],
    ],
    "bar": [
        ["What must you do before serving alcohol to a young-looking guest?", "Check their ID", "Guess their age", "Serve them anyway", "Ask their friends"],
        ["A guest is clearly drunk and asks for another drink. What do you do?", "Politely refuse and offer water or food", "Pour a double", "Let them serve themselves", "Ignore them"],
        ["A drunk guest wants to drive home. What do you do?", "Help them get a taxi or a sober ride", "Hand them their keys", "Wave goodbye", "Sell them coffee and let them drive"],
        ["What is a mocktail?", "A drink with no alcohol", "A very strong drink", "A kind of glass", "A bar fight"],
        ["How old must someone be to drink alcohol in the United States?", "21", "16", "18", "12"],
    ],
    "music": [
        ["How many beats are in each measure of 4/4 time?", "Four", "Three", "Eight", "One"],
        ["What is tempo?", "How fast the music goes", "How loud it is", "The name of a song", "A guitar string"],
        ["What protects your ears at loud shows?", "Earplugs", "Sunglasses", "A hat", "Nothing helps"],
        ["What is a chord?", "Three or more notes played together", "One note", "A drum", "A speaker cable"],
        ["Someone asks for a song you do not have. What do you do?", "Kindly offer something similar", "Yell at them", "Stop the music", "Leave"],
    ],
    "hospitality": [
        ["What is the first step when a guest complains?", "Listen fully", "Argue", "Walk away", "Laugh"],
        ["What does FIFO mean in a kitchen or stockroom?", "First in, first out", "Fry it fast", "Find it, fix it, order", "Free items for owners"],
        ["What is a hotel's occupancy rate?", "The share of rooms filled", "The price of a room", "The number of pools", "The size of the lobby"],
        ["Why remember a regular guest's name?", "It builds loyalty", "It is required by law", "To charge them more", "No reason"],
        ["What should an event plan include?", "Date, venue, budget, guest count and timeline", "Only the cake", "Only the music", "Nothing written"],
    ],
    "transport": [
        ["A passenger needs help boarding with a wheelchair. What do you do?", "Offer help and use the ramp or lift", "Tell them to wait for another day", "Ignore them", "Lift them without asking"],
        ["Why check tickets or boarding passes?", "To make sure each traveler is on the right trip", "To slow everyone down", "To collect autographs", "No reason"],
        ["You find a bag left alone in the station. What do you do?", "Report it to security", "Open it", "Take it home", "Kick it"],
        ["How should heavy bags be lifted?", "Bend your knees and keep your back straight", "Bend at the waist and twist", "Throw them", "Drag them by one strap"],
        ["A train or flight is delayed. What do you tell passengers?", "Calmly share the new time and what to do", "Nothing", "Make up a time", "Tell them to go home"],
    ],
    "driving": [
        ["A school bus has its red lights flashing and stop arm out. What must drivers do?", "Stop and wait", "Speed up to pass", "Honk", "Change lanes and pass"],
        ["What should you do before every trip?", "Check mirrors, brakes and fuel", "Turn up the music", "Skip the checks", "Unbuckle"],
        ["What is the safe following distance in good weather?", "At least three to four seconds behind", "One car length at any speed", "Touching bumpers", "It does not matter"],
        ["It starts to rain hard. What should you do?", "Slow down and leave more space", "Drive faster to get home", "Turn off your lights", "Use cruise control"],
        ["When must everyone wear a seat belt?", "Every trip, every time", "Only on highways", "Only at night", "Never"],
    ],
    "aviation": [
        ["Which four forces act on an airplane?", "Lift, weight, thrust and drag", "Wind, rain, snow and sun", "Speed, color, size and noise", "Fuel, bags, seats and food"],
        ["Which radio call means a life-threatening emergency?", "Mayday", "Roger", "Over", "Hello tower"],
        ["Why do planes take off into the wind?", "More lift at a lower ground speed", "It is quieter", "To save paint", "For the view"],
        ["When should a crew use a checklist?", "Before every flight", "Only the first flight", "Only in good weather", "Never"],
        ["In the phonetic alphabet, what word stands for A?", "Alpha", "Apple", "Arizona", "Anchor"],
    ],
    "entertainment": [
        ["Where should guests go in an emergency at a theater or concert?", "To the nearest lit exit", "Toward the stage", "Into the projector room", "Nowhere, keep sitting"],
        ["A guest is using their phone loudly during the movie. What do you do?", "Kindly ask them to silence it", "Shout at them", "Take their phone", "Ignore it"],
        ["Why tape down cables on a stage?", "So nobody trips", "To make them shiny", "To hide the band", "No reason"],
        ["What is audio description?", "Narration of what happens on screen for blind viewers", "A loud speaker", "A ticket type", "A popcorn flavor"],
        ["A child is lost at the venue. What do you do?", "Stay with them and alert security right away", "Tell them to look alone", "Ignore it", "Make an announcement and leave them"],
    ],
    "film": [
        ["What are the three acts of a story?", "Setup, conflict and resolution", "Start, middle and popcorn", "Red, green and blue", "Lights, camera, action"],
        ["How many frames per second are most movies shot at?", "24", "2", "500", "1"],
        ["What do captions show?", "Dialogue and important sounds as text", "Only the title", "The price", "The director's name"],
        ["What does a film editor do?", "Joins shots together to tell the story", "Builds sets", "Sells tickets", "Drives the actors"],
        ["What is a close-up?", "A shot of a face or a small detail", "A shot of the whole city", "The last scene", "A blooper"],
    ],
    "bank": [
        ["What is a checking account mainly for?", "Everyday spending and paying bills", "Storing jewelry", "Buying cars only", "Nothing"],
        ["Why keep customer information private?", "To protect their money and identity", "It is not important", "To sell it", "To slow things down"],
        ["What helps a credit score go up?", "Paying bills on time", "Missing payments", "Opening many cards at once", "Never paying"],
        ["A customer wants to withdraw more than their balance. What do you do?", "Explain the balance and what they can withdraw", "Give them the money anyway", "Laugh", "Close their account"],
        ["What is interest on a savings account?", "Money the bank pays you for saving", "A fee for opening the door", "A kind of loan", "A bank card"],
    ],
    "office": [
        ["How should you answer a work phone call?", "Greet the caller, say the business name and offer help", "Say 'What?'", "Let it ring", "Hang up"],
        ["You get two urgent tasks at once. What do you do?", "Ask your supervisor which comes first", "Do neither", "Pick the easiest and hide", "Complain loudly"],
        ["Why keep files organized?", "So anyone can find information quickly", "To fill the cabinet", "It does not matter", "To lose things"],
        ["A caller is upset. What helps most?", "Listen calmly and help solve the problem", "Hang up", "Yell back", "Put them on hold forever"],
        ["What is a budget?", "A plan for how money is spent and saved", "A type of bank", "A coin", "A sale"],
    ],
    "farm": [
        ["Why do farmers rotate crops?", "To keep soil healthy and reduce pests", "To make fields bigger", "To use more water", "For fun"],
        ["How often can a healthy hen lay an egg?", "About once a day", "Ten times a day", "Once a year", "Never"],
        ["What is compost?", "Broken-down scraps that feed the soil", "A tractor part", "A type of fence", "A pesticide"],
        ["What do all farm animals need every day?", "Clean water and food", "Television", "Candy", "Nothing"],
        ["Which plants add nitrogen to the soil?", "Beans and peas", "Corn", "Wheat", "Grass"],
    ],
    "animal": [
        ["How should you approach a scared dog?", "Slowly and calmly, letting it sniff your hand", "Run straight at it", "Shout", "Grab its tail"],
        ["What do all pets need every day?", "Fresh water, food and care", "Television", "Soda", "Nothing"],
        ["Why do pets get vaccines?", "To protect them from diseases", "To make them sleepy", "To change their color", "For fun"],
        ["A cat stops eating for days. What should happen?", "See a veterinarian", "Wait a month", "Give it chocolate", "Nothing"],
        ["Which food is poisonous to dogs?", "Chocolate", "Plain cooked chicken", "Carrots", "Dog food"],
    ],
    "psychology": [
        ["What helps most when someone shares a worry?", "Listening without judging", "Interrupting", "Telling them to get over it", "Changing the subject"],
        ["Why keep counseling conversations private?", "So people feel safe to talk", "To gossip later", "It does not matter", "To save paper"],
        ["What is a healthy way to handle stress?", "Exercise, rest and talking to someone", "Never sleeping", "Skipping meals", "Keeping it all inside"],
        ["What is empathy?", "Understanding how someone else feels", "Being angry", "Ignoring others", "A type of medicine"],
        ["Someone says they might hurt themselves. What do you do?", "Take it seriously and get them help right away", "Ignore it", "Laugh", "Tell them later"],
    ],
    "engineering": [
        ["What is rebar used for?", "Making concrete stronger", "Painting bridges", "Lighting roads", "Holding water"],
        ["Why do roads need good drainage?", "So water does not damage them or cause crashes", "For decoration", "To make them louder", "No reason"],
        ["What is the first thing on a construction site?", "Safety gear and a safety plan", "Lunch", "Music", "A ribbon cutting"],
        ["What makes a crosswalk accessible?", "Curb ramps and signals with sounds", "Bright paint only", "Stairs", "No signals"],
        ["Why inspect bridges?", "To find damage before it becomes dangerous", "To count cars", "To paint them", "For fun"],
    ],
    "justice": [
        ["What does a detective need before arresting someone?", "Evidence", "A guess", "A rumor", "Permission from a friend"],
        ["Why keep evidence in a sealed, labeled bag?", "So it stays reliable for court", "To hide it", "To lose it", "For decoration"],
        ["What is a paralegal's job?", "Help lawyers prepare cases and papers", "Arrest people", "Fly planes", "Cook meals"],
        ["Everyone accused of a crime is considered what until proven guilty?", "Innocent", "Guilty", "Famous", "Lucky"],
        ["What should you do with private case files?", "Keep them locked and confidential", "Share them online", "Leave them on the bus", "Read them aloud"],
    ],
    "sports": [
        ["Why warm up before exercise?", "To get muscles ready and prevent injury", "To get tired", "No reason", "To skip the workout"],
        ["What does RICE stand for?", "Rest, ice, compression, elevation", "Run, ignore, carry on, exercise", "Rice for dinner", "Red, ice, cold, easy"],
        ["How do you prevent dehydration?", "Drink water before, during and after", "Drink nothing", "Only drink soda", "Eat salt"],
        ["Which sport was made for blind and low-vision athletes?", "Goalball", "Darts", "Archery only", "Ping pong"],
        ["A swimmer is struggling. What should a lifeguard do?", "Signal, enter safely and use a rescue tube", "Wait and watch", "Yell at them", "Call a friend"],
    ],
}

# ---------------------------------------------------------------------------
# Stores. Item effects: furniture (goes in your home), mental, health, energy, care (children),
# baby, gifts, groceries. Prices in dollars.
# ---------------------------------------------------------------------------
def _item(name, price, desc, **effects):
    it = {"name": name, "price": price, "desc": desc}
    it.update(effects)
    return it


MALL_STORES = [
    {"id": "furniture", "name": "Hearth and Home Furniture", "kind": "Furniture", "sound": "couch_sit", "items": [
        _item("Queen Bed with Memory Foam Mattress", 1200, "Sleep better and wake up with more energy.", furniture=True, energy=20),
        _item("Dining Table with Six Chairs", 850, "Room for the whole family at dinner.", furniture=True, mental=5),
        _item("Recliner Armchair", 520, "A soft recliner for reading and naps.", furniture=True, mental=4),
        _item("Bookshelf", 180, "A tall oak bookshelf.", furniture=True),
        _item("Kids' Bunk Beds", 640, "Bunk beds with a little ladder.", furniture=True, care=8),
        _item("Baby Crib and Changing Table", 480, "A safe crib and a changing table.", furniture=True, care=10, baby=True),
    ]},
    {"id": "clothing", "name": "Thread and Thimble Fashion", "kind": "Clothing", "sound": "hangers", "items": [
        _item("Blue Jeans", 60, "Classic straight-leg jeans.", mental=2),
        _item("Business Suit", 320, "A sharp suit for interviews and big days.", mental=5),
        _item("Summer Dress", 75, "A light flowered dress.", mental=3),
        _item("Winter Coat", 180, "A warm hooded coat.", health=3),
        _item("Cozy Sweater", 55, "A soft knit sweater.", mental=2),
        _item("Rain Jacket", 90, "Keeps you dry on the way to work.", health=2),
    ]},
    {"id": "shoes", "name": "Stride Shoe Company", "kind": "Shoes", "sound": "footstep", "items": [
        _item("Running Shoes", 110, "Light, cushioned running shoes.", health=3),
        _item("Work Boots", 140, "Steel-toe boots for safe work.", health=2),
        _item("Dress Shoes", 120, "Polished leather shoes.", mental=2),
        _item("Fuzzy Slippers", 25, "Warm slippers for home.", mental=2),
    ]},
    {"id": "sports", "name": "Peak Performance Sports", "kind": "Sports", "sound": "footstep", "items": [
        _item("Basketball", 30, "Shoot hoops at the park.", health=3),
        _item("Bicycle and Helmet", 420, "Ride for fun and exercise.", health=8),
        _item("Yoga Mat", 35, "Stretch and breathe at home.", mental=4, health=2),
        _item("Set of Dumbbells", 120, "Build strength at home.", health=5),
        _item("Goalball and Eyeshades", 80, "The team sport made for blind athletes.", health=4, mental=3),
        _item("Tent and Sleeping Bags", 260, "Camp under the stars.", mental=6),
    ]},
    {"id": "tech", "name": "Circuit Grove Electronics", "kind": "Technology", "sound": "computer_on", "items": [
        _item("Laptop Computer", 950, "A fast laptop for school and work.", mental=4),
        _item("Tablet", 420, "A tablet for reading, games and video calls.", mental=3),
        _item("Smart Speaker", 90, "Ask for weather, music and timers by voice.", mental=3),
        _item("Noise-Cancelling Headphones", 280, "Quiet the world and hear every note.", mental=4),
        _item("Braille Display", 1400, "A refreshable braille display for your computer and phone.", mental=6),
        _item("Video Game Console", 500, "Play with friends online.", mental=6),
    ]},
    {"id": "jewelry", "name": "Gilded Hour Jewelers", "kind": "Jewelry", "sound": "keys_jingle", "items": [
        _item("Gold Engagement Ring", 2500, "A diamond ring for a very special question.", mental=8, gift=True),
        _item("Wedding Bands for Two", 1200, "Matching bands.", mental=6, gift=True),
        _item("Silver Necklace", 180, "A delicate silver chain with a heart.", gift=True, mental=3),
        _item("Pearl Earrings", 260, "Classic white pearls.", gift=True, mental=3),
        _item("Talking Watch", 150, "Speaks the time at the touch of a button.", mental=3),
        _item("Charm Bracelet", 120, "Add a charm for every memory.", gift=True, mental=2),
    ]},
    {"id": "books", "name": "Paper Lantern Books", "kind": "Books", "sound": "page_turn", "items": [
        _item("Bestselling Mystery Novel", 18, "A page-turner you cannot put down.", mental=4),
        _item("Cookbook", 30, "Easy, healthy family recipes.", health=2, mental=2),
        _item("Braille Picture Book for Kids", 25, "Touch and read together.", care=6),
        _item("Audiobook Gift Card", 50, "Ten hours of stories in your ears.", mental=4),
        _item("Study Guide for College", 40, "Helps you prepare for college exams.", mental=3),
        _item("Journal with a Lock", 15, "Write down your thoughts.", mental=3),
    ]},
    {"id": "lingerie", "name": "Silk and Secrets Lingerie", "kind": "Lingerie and sleepwear", "sound": "hangers", "items": [
        _item("Satin Pajama Set", 70, "Soft satin pajamas.", mental=4, energy=5),
        _item("Plush Robe", 85, "A thick, fluffy robe.", mental=4),
        _item("Lace Bra and Panty Set", 65, "A pretty everyday set.", mental=3),
        _item("Signature Perfume Mist", 30, "A sweet vanilla and flower mist.", mental=3, gift=True),
        _item("Cozy Lounge Set", 60, "Joggers and a hoodie for lazy days.", mental=3),
    ]},
    {"id": "bath", "name": "Bubble and Bloom Bath and Body", "kind": "Bath and body", "sound": "shower", "items": [
        _item("Three-Wick Candle", 25, "Fills a room with a warm scent.", mental=4),
        _item("Body Lotion and Shower Gel Set", 30, "Cucumber melon scent.", mental=3, gift=True),
        _item("Bath Bombs, Six Pack", 22, "Fizz and relax in a warm bath.", mental=5),
        _item("Hand Soap Trio", 18, "Three foaming hand soaps.", health=2),
        _item("Wall Plug Air Freshener", 12, "Home smells fresh all week.", mental=2),
        _item("Gift Basket", 60, "A ribbon basket of lotions and soaps.", gift=True, mental=3),
    ]},
    {"id": "toys", "name": "Toy Treehouse", "kind": "Toys", "sound": "shopping_bag", "items": [
        _item("Teddy Bear", 25, "A huggable teddy bear.", care=8),
        _item("Building Blocks Set", 45, "Five hundred colorful blocks.", care=8),
        _item("Talking Board Game", 35, "A family board game with audio.", care=6, mental=4),
        _item("Remote Control Car", 60, "Zoom around the living room.", care=8),
        _item("Doll House", 120, "A three-story doll house.", care=10),
        _item("Beeping Soccer Ball", 30, "A ball with a bell inside so everyone can play.", care=7),
    ]},
    {"id": "baby", "name": "Little Sprout Baby Boutique", "kind": "Baby clothes", "sound": "shopping_bag", "items": [
        _item("Onesies, Five Pack", 30, "Soft cotton onesies.", care=8, baby=True),
        _item("Baby Sleep Sack", 28, "A safe wearable blanket.", care=8, baby=True),
        _item("Tiny Sneakers", 22, "First walking shoes.", care=6, baby=True),
        _item("Hooded Baby Towel", 18, "A towel with bear ears.", care=5, baby=True),
        _item("Diaper Bag", 65, "Room for diapers, bottles and wipes.", care=6, baby=True),
        _item("Stroller", 240, "A smooth-riding stroller.", care=10, baby=True),
    ]},
    {"id": "kids", "name": "Rainbow Kids Clothing", "kind": "Kids' clothing", "sound": "hangers", "items": [
        _item("School Uniform Set", 45, "Polo and pants for school.", care=6),
        _item("Kids' Rain Boots", 30, "Splash in every puddle.", care=5),
        _item("Light-Up Sneakers", 40, "They flash with every step.", care=6),
        _item("Winter Snowsuit", 70, "Warm for sledding.", care=6),
    ]},
    {"id": "beauty", "name": "Glow Beauty Bar", "kind": "Beauty and makeup", "sound": "shopping_bag", "items": [
        _item("Makeup Kit", 55, "Everyday makeup in a zip case.", mental=3),
        _item("Hair Dryer", 70, "Fast drying, less frizz.", mental=2),
        _item("Skin Care Set", 48, "Cleanser, toner and moisturizer.", health=2, mental=2),
        _item("Nail Polish Collection", 20, "Ten bright colors.", mental=2),
    ]},
    {"id": "music", "name": "Harmony Music Store", "kind": "Musical instruments", "sound": "concert_crowd", "items": [
        _item("Acoustic Guitar", 300, "Learn your first chords.", mental=6),
        _item("Electronic Drum Kit", 650, "Play drums with headphones.", mental=6),
        _item("Keyboard Piano", 280, "Sixty-one keys and lots of sounds.", mental=5),
        _item("Ukulele", 70, "Small, happy and easy to learn.", mental=4),
    ]},
    {"id": "games", "name": "Level Up Video Games", "kind": "Video games", "sound": "computer_on", "items": [
        _item("Audio Adventure Game", 30, "A game you play by sound.", mental=5),
        _item("Racing Game", 60, "Race with friends.", mental=4),
        _item("Wireless Controller", 70, "An extra controller for a friend.", mental=2),
    ]},
    {"id": "home", "name": "Kitchen and Bath Emporium", "kind": "Home goods", "sound": "dishes", "items": [
        _item("Cookware Set", 160, "Pots and pans for every recipe.", health=2),
        _item("Fluffy Towels", 45, "Thick bath towels.", mental=2),
        _item("Talking Kitchen Scale", 40, "Speaks every weight.", health=1),
        _item("Coffee Maker", 90, "Fresh coffee every morning.", energy=5),
    ]},
    {"id": "eyewear", "name": "Clear View Eyewear", "kind": "Eyewear", "sound": "page_turn", "items": [
        _item("Sunglasses", 90, "Protect your eyes from the sun.", health=2),
        _item("Reading Glasses", 30, "Make small print easier.", mental=1),
        _item("Hand Magnifier with Light", 55, "A lighted magnifier for low vision.", mental=3),
    ]},
    {"id": "candy", "name": "Sugar Plum Candy Shoppe", "kind": "Candy", "sound": "shopping_bag", "items": [
        _item("Box of Chocolates", 25, "Twenty-four chocolates.", mental=3, gift=True),
        _item("Bag of Gummy Bears", 6, "Sweet and chewy.", mental=1),
        _item("Saltwater Taffy", 8, "Fifty flavors.", mental=1),
    ]},
    {"id": "party", "name": "Confetti Party Supply", "kind": "Party supplies", "sound": "shopping_bag", "items": [
        _item("Birthday Party Kit", 45, "Balloons, banners, plates and hats.", care=6, mental=3),
        _item("Wrapping Paper and Bows", 15, "Make any gift look special.", mental=1),
    ]},
    {"id": "phones", "name": "Signal Phone Store", "kind": "Phones and cases", "sound": "phone_text", "items": [
        _item("Phone Case", 35, "A tough case for your phone.", mental=1),
        _item("Wireless Earbuds", 130, "Hear calls and music.", mental=3),
        _item("Portable Charger", 40, "Never run out of battery.", mental=1),
    ]},
]

TOWN_SHOPS = [
    {"id": "hardware", "name": "Iron Nail Hardware", "kind": "Hardware", "sound": "build_hammer", "items": [
        _item("Toolbox Set", 120, "Hammer, screwdrivers, wrenches and pliers.", mental=2),
        _item("Smoke Alarms, Two Pack", 40, "Keep your home safe.", health=3),
        _item("Paint and Rollers", 60, "Brighten up a room.", mental=3),
        _item("Garden Hose", 30, "Water the garden.", mental=1),
    ]},
    {"id": "pharmacy", "name": "Corner Pharmacy", "kind": "Pharmacy", "sound": "vitamins", "items": [
        _item("First Aid Kit", 30, "Bandages, gauze and ointment.", health=5),
        _item("Daily Vitamins", 15, "One a day.", health=4),
        _item("Cold Medicine", 12, "Helps you feel better faster.", health=6),
        _item("Talking Thermometer", 25, "Speaks the temperature.", health=2),
        _item("Pill Organizer with Braille", 10, "Seven days, marked in braille.", health=2),
    ]},
    {"id": "garden", "name": "Green Thumb Garden Center", "kind": "Garden center", "sound": "grass_step", "items": [
        _item("Vegetable Seeds", 12, "Tomatoes, beans and peppers.", mental=3, health=1),
        _item("Potted Fruit Tree", 80, "A dwarf lemon tree.", mental=4, furniture=True),
        _item("Bag of Compost", 15, "Rich soil for your garden.", mental=1),
    ]},
    {"id": "appliances", "name": "Bright Spark Appliances", "kind": "Appliances", "sound": "microwave", "items": [
        _item("Washer and Dryer", 1300, "Clean clothes at home.", furniture=True, mental=4),
        _item("Dishwasher", 650, "No more washing dishes by hand.", furniture=True, mental=3),
        _item("Air Fryer", 110, "Crispy food with less oil.", health=2),
        _item("Robot Vacuum", 300, "Cleans the floor while you rest.", furniture=True, energy=5),
    ]},
    {"id": "auto", "name": "Open Road Auto Parts", "kind": "Auto parts", "sound": "gear", "items": [
        _item("Car Emergency Kit", 50, "Jumper cables, flares and a blanket.", health=2),
        _item("Wiper Blades", 25, "See clearly in the rain.", mental=1),
        _item("Motor Oil", 35, "Keeps your engine running smooth.", mental=1),
    ]},
    {"id": "office", "name": "Paper Trail Office Supply", "kind": "Office and school supplies", "sound": "class_writing", "items": [
        _item("Backpack and School Supplies", 45, "Notebooks, pencils and folders.", care=6),
        _item("Desk Lamp", 35, "Bright light for homework.", mental=1),
        _item("Braille Label Maker", 70, "Label everything at home.", mental=3),
    ]},
    {"id": "dollar", "name": "Penny Saver Dollar Store", "kind": "Dollar store", "sound": "cash", "items": [
        _item("Cleaning Supplies Bundle", 8, "Sponges, spray and paper towels.", health=1),
        _item("Greeting Card", 2, "Say happy birthday.", gift=True),
        _item("Snack Mix", 3, "Something to munch.", energy=3),
    ]},
    {"id": "farm_supply", "name": "Prairie Farm and Feed", "kind": "Farm supply", "sound": "farm_chicken", "items": [
        _item("Chicken Feed", 25, "A month of feed for your hens.", mental=1),
        _item("Hay Bales, Ten", 60, "Winter hay for the animals.", mental=1),
        _item("Work Gloves", 15, "Tough leather gloves.", health=1),
    ]},
]

# ---------------------------------------------------------------------------
# Restaurants, bars and clubs. Menu items: [name, price, what it is, energy, health, mental, alcohol].
# ---------------------------------------------------------------------------
RESTAURANTS = [
    {"id": "saffron", "name": "Saffron and Sage", "kind": "restaurant", "city": "Ironport", "cuisine": "Indian and Persian fusion",
     "menu": [["Butter Chicken with Garlic Naan", 18, "Creamy tomato curry with warm naan.", 30, 2, 5, 0],
              ["Lamb Kebab with Saffron Rice", 22, "Grilled lamb with jeweled rice and pistachios.", 32, 3, 5, 0],
              ["Chana Masala", 14, "Spiced chickpeas, a hearty vegetarian favorite.", 25, 5, 4, 0],
              ["Mango Lassi", 6, "A cold mango yogurt drink.", 8, 1, 3, 0],
              ["Rosewater Pistachio Ice Cream", 7, "Persian ice cream with rose and pistachio.", 6, 0, 5, 0]]},
    {"id": "copper", "name": "Copper Kettle Diner", "kind": "restaurant", "city": "Maple Ridge", "cuisine": "American diner",
     "menu": [["Stack of Buttermilk Pancakes", 10, "Three pancakes with maple syrup.", 28, 0, 5, 0],
              ["Bacon Cheeseburger and Fries", 14, "A classic diner burger.", 32, -2, 6, 0],
              ["Chicken and Waffles", 15, "Crispy chicken on a Belgian waffle.", 32, -1, 6, 0],
              ["Garden Salad", 9, "Greens, tomatoes and ranch.", 15, 6, 2, 0],
              ["Chocolate Milkshake", 6, "Thick and cold.", 10, -1, 5, 0]]},
    {"id": "sakura", "name": "Sakura Lantern", "kind": "restaurant", "city": "Harbor Point", "cuisine": "Japanese sushi and ramen",
     "menu": [["Tonkotsu Ramen", 16, "Rich pork broth with noodles and a soft egg.", 30, 2, 6, 0],
              ["Rainbow Sushi Roll", 18, "Tuna, salmon and avocado.", 22, 5, 5, 0],
              ["Vegetable Tempura", 11, "Lightly fried seasonal vegetables.", 18, 1, 4, 0],
              ["Miso Soup", 4, "Warm and comforting.", 8, 3, 3, 0],
              ["Green Tea Mochi", 6, "Sweet rice cakes with ice cream.", 6, 0, 4, 0]]},
    {"id": "bayou", "name": "Bayou Lantern Kitchen", "kind": "restaurant", "city": "Lakeshore", "cuisine": "Cajun and Creole",
     "menu": [["Shrimp and Andouille Gumbo", 17, "Dark roux gumbo over rice.", 30, 3, 6, 0],
              ["Crawfish Etouffee", 19, "Crawfish smothered in a buttery sauce.", 30, 2, 6, 0],
              ["Red Beans and Rice", 12, "A Monday tradition.", 28, 4, 4, 0],
              ["Fried Green Tomatoes", 9, "Crispy with remoulade.", 14, 1, 4, 0],
              ["Beignets", 7, "Three hot doughnuts under powdered sugar.", 10, -1, 6, 0]]},
    {"id": "trattoria", "name": "Nonna Rosa's Trattoria", "kind": "restaurant", "city": "Cedar Falls", "cuisine": "Italian",
     "menu": [["Lasagna Bolognese", 18, "Layers of pasta, meat sauce and ricotta.", 34, 1, 6, 0],
              ["Wood-Fired Margherita Pizza", 15, "Tomato, mozzarella and basil.", 30, 1, 6, 0],
              ["Mushroom Risotto", 17, "Creamy rice with wild mushrooms.", 28, 2, 5, 0],
              ["Minestrone Soup", 8, "Vegetable and bean soup.", 15, 6, 3, 0],
              ["Tiramisu", 8, "Coffee and mascarpone layers.", 8, 0, 6, 0]]},
    {"id": "cantina", "name": "Casa Colibri Cantina", "kind": "restaurant", "city": "Desert Springs", "cuisine": "Mexican",
     "menu": [["Street Tacos, Three", 12, "Carne asada with onion, cilantro and lime.", 26, 2, 6, 0],
              ["Chicken Mole Enchiladas", 16, "Rich chocolate and chili sauce.", 30, 2, 6, 0],
              ["Veggie Burrito Bowl", 13, "Rice, beans, peppers and guacamole.", 28, 6, 4, 0],
              ["Chips and Fresh Salsa", 6, "Warm chips and salsa.", 10, 1, 3, 0],
              ["Churros with Chocolate", 7, "Cinnamon sugar churros.", 8, -1, 5, 0]]},
    {"id": "addis", "name": "Blue Nile Ethiopian Table", "kind": "restaurant", "city": "Granite City", "cuisine": "Ethiopian",
     "menu": [["Doro Wat with Injera", 18, "Spicy chicken stew on spongy flatbread.", 30, 3, 6, 0],
              ["Vegetarian Combo Platter", 16, "Lentils, greens and cabbage to share.", 28, 7, 5, 0],
              ["Beef Tibs", 19, "Sizzling beef with rosemary.", 32, 2, 5, 0],
              ["Ethiopian Coffee Ceremony", 6, "Freshly roasted coffee, served three times.", 15, 0, 6, 0]]},
    {"id": "seoul", "name": "Seoul Garden Barbecue", "kind": "restaurant", "city": "Sunvale", "cuisine": "Korean barbecue",
     "menu": [["Bulgogi Barbecue for Two", 32, "Grill sweet marinated beef at your table.", 34, 2, 8, 0],
              ["Bibimbap", 15, "Rice bowl with vegetables and a fried egg.", 28, 6, 5, 0],
              ["Kimchi Pancake", 10, "Crispy and tangy.", 16, 2, 4, 0],
              ["Korean Fried Chicken", 17, "Extra crunchy with sweet chili glaze.", 30, -1, 6, 0]]},
    {"id": "greek", "name": "Olive Grove Taverna", "kind": "restaurant", "city": "Ocean Bay", "cuisine": "Greek and Mediterranean",
     "menu": [["Grilled Fish with Lemon", 24, "Today's catch with olive oil and herbs.", 28, 7, 6, 0],
              ["Gyro Platter", 15, "Lamb gyro with tzatziki and fries.", 30, 1, 5, 0],
              ["Spanakopita", 11, "Spinach and feta pie.", 20, 4, 4, 0],
              ["Baklava", 6, "Honey, walnuts and flaky pastry.", 8, 0, 5, 0]]},
    {"id": "vegan", "name": "Sprout and Sunflower", "kind": "restaurant", "city": "Westbrook", "cuisine": "Farm-to-table vegan",
     "menu": [["Rainbow Buddha Bowl", 14, "Quinoa, roasted vegetables and tahini.", 26, 9, 5, 0],
              ["Jackfruit Barbecue Sandwich", 13, "Smoky pulled jackfruit.", 26, 5, 5, 0],
              ["Butternut Squash Soup", 8, "Creamy without any cream.", 15, 7, 4, 0],
              ["Green Smoothie", 7, "Spinach, banana and mango.", 12, 8, 3, 0],
              ["Avocado Chocolate Mousse", 8, "Rich and dairy-free.", 8, 2, 5, 0]]},
    {"id": "smokehouse", "name": "Pine Ridge Smokehouse", "kind": "restaurant", "city": "Pine Junction", "cuisine": "Texas barbecue",
     "menu": [["Brisket Plate", 22, "Slow-smoked brisket with two sides.", 34, 0, 6, 0],
              ["Pulled Pork Sandwich", 14, "With coleslaw on top.", 30, 0, 5, 0],
              ["Mac and Cheese", 7, "Baked with a crunchy top.", 18, -1, 5, 0],
              ["Peach Cobbler", 7, "Warm with vanilla ice cream.", 8, -1, 6, 0]]},
    {"id": "brass_owl", "name": "The Brass Owl Tavern", "kind": "bar", "city": "Maple Ridge", "cuisine": "Cozy neighborhood pub",
     "menu": [["Local Craft Beer", 7, "A cold pint from the Maple Ridge brewery.", 0, -1, 4, 1],
              ["Old Fashioned", 12, "Bourbon, bitters and an orange peel.", 0, -1, 5, 1],
              ["Virgin Mojito Mocktail", 6, "Mint, lime and soda. No alcohol.", 4, 1, 4, 0],
              ["Loaded Nachos", 11, "Cheese, jalapenos and sour cream.", 22, -1, 5, 0],
              ["Fish and Chips", 15, "Beer-battered cod with fries.", 30, 0, 5, 0]]},
    {"id": "velvet", "name": "The Velvet Note Jazz Lounge", "kind": "bar", "city": "Granite City", "cuisine": "Live jazz and cocktails",
     "menu": [["Espresso Martini", 14, "Vodka, coffee liqueur and espresso.", 6, -1, 5, 1],
              ["Glass of Red Wine", 11, "A smooth Cabernet.", 0, 0, 5, 1],
              ["Sparkling Lavender Lemonade", 6, "No alcohol.", 4, 1, 4, 0],
              ["Charcuterie Board", 18, "Cheeses, meats, fruit and crackers.", 18, 1, 5, 0]]},
    {"id": "neon", "name": "Neon Lighthouse Dance Club", "kind": "club", "city": "Ironport", "cuisine": "Dance club with DJs",
     "menu": [["Blue Lagoon Cocktail", 13, "Vodka, blue curacao and lemonade.", 0, -1, 5, 1],
              ["Energy Mocktail", 8, "Fruit punch with a citrus kick. No alcohol.", 10, 0, 4, 0],
              ["Bottle of Water", 3, "Stay hydrated on the dance floor.", 3, 3, 1, 0],
              ["Late-Night Sliders", 12, "Three mini burgers.", 22, -1, 5, 0]]},
    {"id": "starlight", "name": "Starlight Rooftop Club", "kind": "club", "city": "Ocean Bay", "cuisine": "Rooftop club over the ocean",
     "menu": [["Pina Colada", 13, "Rum, pineapple and coconut.", 0, -1, 6, 1],
              ["Sunset Spritz Mocktail", 7, "Orange, grapefruit and soda. No alcohol.", 4, 1, 4, 0],
              ["Coconut Shrimp", 14, "Crispy shrimp with sweet chili sauce.", 20, 0, 5, 0],
              ["Tropical Fruit Platter", 10, "Pineapple, mango and papaya.", 12, 5, 4, 0]]},
    {"id": "honky", "name": "Dusty Boots Country Bar", "kind": "bar", "city": "Redstone", "cuisine": "Country music and line dancing",
     "menu": [["Ice-Cold Lager", 6, "A frosty long-neck.", 0, -1, 4, 1],
              ["Whiskey Lemonade", 10, "Sweet, sour and strong.", 0, -1, 5, 1],
              ["Sweet Tea", 3, "Southern style. No alcohol.", 4, 0, 3, 0],
              ["Chili Cheese Fries", 9, "A cowboy-size basket.", 22, -2, 5, 0]]},
]
VENUE_ACTIONS = {
    "restaurant": "You enjoyed a relaxing meal.",
    "bar": "You chatted with the regulars and listened to the music.",
    "club": "You danced under the lights until your feet hurt.",
}

# ---------------------------------------------------------------------------
# Travel: airport, train station and bus station.
# ---------------------------------------------------------------------------
TRAVEL = [
    {"id": "air", "name": "Open World International Airport", "short": "plane", "base": 89, "per_km": 0.90, "kmh": 650,
     "stations": ["Granite City", "Ironport", "Ocean Bay", "Sunvale", "Desert Springs", "Snowpeak", "Harbor Point"],
     "sounds": ["airport", "plane_takeoff"],
     "about": "Check in, go through security, board at the gate and fly to another city's airport."},
    {"id": "train", "name": "Open World Rail Central Station", "short": "train", "base": 18, "per_km": 0.35, "kmh": 140,
     "stations": ["Maple Ridge", "Ironport", "Cedar Falls", "Sunvale", "Harbor Point", "Lakeshore", "Pine Junction",
                  "Granite City", "Westbrook", "Redstone"],
     "sounds": ["train"],
     "about": "Buy a ticket, wait on the platform and ride the train in comfort."},
    {"id": "bus", "name": "Open World Transit Bus Station", "short": "bus", "base": 4, "per_km": 0.15, "kmh": 70,
     "stations": None,  # buses stop in every town
     "sounds": ["bus"],
     "about": "The cheapest way to get around. Buses stop in every town."},
]

# ---------------------------------------------------------------------------
# Concerts and the movie theater. All artists and films are made up for Open World.
# ---------------------------------------------------------------------------
CONCERTS = [
    {"id": "luna", "artist": "Luna and the Lighthouse", "genre": "pop", "venue": "Riverside Amphitheater", "price": 75,
     "about": "Sing-along pop anthems and a confetti finale."},
    {"id": "dusty", "artist": "Dusty Road Revival", "genre": "country", "venue": "Redstone Rodeo Arena", "price": 60,
     "about": "Fiddles, steel guitar and songs about home."},
    {"id": "brass", "artist": "Midnight Brass Collective", "genre": "jazz", "venue": "The Velvet Note Jazz Lounge", "price": 45,
     "about": "Smooth saxophone and a swinging big band."},
    {"id": "thunder", "artist": "Thunder Valley", "genre": "rock", "venue": "Granite City Stadium", "price": 95,
     "about": "Loud guitars, big drums and fireworks."},
    {"id": "grace", "artist": "Grace Notes Gospel Choir", "genre": "gospel", "venue": "Maple Ridge Community Church", "price": 25,
     "about": "A hundred voices raising the roof."},
    {"id": "orchestra", "artist": "Open World Symphony Orchestra", "genre": "classical", "venue": "Sunvale Concert Hall", "price": 55,
     "about": "A night of symphonies, with a talk before the show."},
    {"id": "verse", "artist": "MC Verse and the Night Shift", "genre": "hip hop", "venue": "Ironport Arena", "price": 80,
     "about": "Fast rhymes and a live band."},
    {"id": "salsa", "artist": "Fuego Latino", "genre": "salsa and Latin", "venue": "Casa Colibri Courtyard", "price": 40,
     "about": "Dance to trumpets, congas and timbales."},
]
MOVIES = [
    {"id": "starlight", "title": "The Last Lighthouse", "genre": "adventure", "rating": "PG", "minutes": 118, "price": 13,
     "about": "A lighthouse keeper's daughter sails into a storm to save her town."},
    {"id": "galaxy", "title": "Galaxy Bakery", "genre": "animated comedy", "rating": "G", "minutes": 95, "price": 11,
     "about": "A robot baker opens a cupcake shop on the moon."},
    {"id": "detective", "title": "The Clockmaker's Secret", "genre": "mystery", "rating": "PG-13", "minutes": 124, "price": 13,
     "about": "A blind detective solves a museum theft by sound alone."},
    {"id": "racing", "title": "Open Road Thunder", "genre": "action", "rating": "PG-13", "minutes": 131, "price": 14,
     "about": "Two truckers race across the country to deliver a life-saving cargo."},
    {"id": "romance", "title": "Letters from Lakeshore", "genre": "romance", "rating": "PG", "minutes": 110, "price": 12,
     "about": "Two pen pals finally meet at the lake where their letters began."},
    {"id": "haunted", "title": "The Whispering Farmhouse", "genre": "spooky family", "rating": "PG", "minutes": 98, "price": 12,
     "about": "Three kids find out the ghost in the barn just wants a friend."},
    {"id": "sports", "title": "Goalball Gold", "genre": "sports drama", "rating": "PG", "minutes": 115, "price": 12,
     "about": "A blind athlete leads an underdog team to the championship."},
    {"id": "doc", "title": "Wings Over Snowpeak", "genre": "nature documentary", "rating": "G", "minutes": 85, "price": 10,
     "about": "Follow eagles through one year in the mountains."},
]
SNACKS = [["Large Popcorn with Butter", 9], ["Nachos with Cheese", 8], ["Box of Candy", 5], ["Large Soda", 6],
          ["Hot Pretzel", 7], ["Bottle of Water", 4]]

# ---------------------------------------------------------------------------
# Places to live (rentals) in every town, shown with workplaces on the Map tab.
# ---------------------------------------------------------------------------
RENTALS = [
    {"id": "r_maple", "name": "Maple Court Apartments", "city": "Maple Ridge", "rent": 350, "about": "Two bedrooms near the park."},
    {"id": "r_iron", "name": "Ironport Riverside Lofts", "city": "Ironport", "rent": 620, "about": "Brick lofts by the river."},
    {"id": "r_cedar", "name": "Cedar Falls Garden Duplex", "city": "Cedar Falls", "rent": 480, "about": "A duplex with its own garden."},
    {"id": "r_sun", "name": "Sunvale Family Townhomes", "city": "Sunvale", "rent": 700, "about": "Three bedrooms near the schools."},
    {"id": "r_harbor", "name": "Harbor Point Sea Breeze Flats", "city": "Harbor Point", "rent": 560, "about": "Hear the gulls from your balcony."},
    {"id": "r_red", "name": "Redstone Mesa Apartments", "city": "Redstone", "rent": 400, "about": "Desert views and a pool."},
    {"id": "r_lake", "name": "Lakeshore Cottages for Rent", "city": "Lakeshore", "rent": 520, "about": "Small cottages by the water."},
    {"id": "r_pine", "name": "Pine Junction Cabins", "city": "Pine Junction", "rent": 380, "about": "Cabins in the woods."},
    {"id": "r_granite", "name": "Granite City Tower Apartments", "city": "Granite City", "rent": 900, "about": "High-rise living downtown."},
    {"id": "r_west", "name": "Westbrook Farmhouse Rooms", "city": "Westbrook", "rent": 300, "about": "Rooms in a big farmhouse."},
    {"id": "r_ocean", "name": "Ocean Bay Beach Condos", "city": "Ocean Bay", "rent": 1100, "about": "Steps from the sand."},
    {"id": "r_snow", "name": "Snowpeak Ski Lodge Suites", "city": "Snowpeak", "rent": 750, "about": "Ski right to your door."},
    {"id": "r_willow", "name": "Willow Farm Bunkhouse", "city": "Willow Farm", "rent": 250, "about": "Simple rooms with a farm breakfast."},
    {"id": "r_desert", "name": "Desert Springs Casitas", "city": "Desert Springs", "rent": 650, "about": "Adobe casitas by the hot springs."},
]

# Where each kind of workplace is, so the Map tab can list places to work in every town.
WORKPLACE_CITIES = {
    "Maple Ridge General Hospital": "Maple Ridge", "Maple Ridge Elementary School": "Maple Ridge",
    "Little Sprouts Preschool": "Maple Ridge", "Sunvale Middle School": "Sunvale", "Lakeshore High School": "Lakeshore",
    "Cedar Falls Family Doctors": "Cedar Falls", "Sunvale Children's Clinic": "Sunvale", "Bright Smile Dental": "Harbor Point",
    "Open World Mall": "Sunvale", "Open World International Airport": "Granite City", "Open World Rail": "Maple Ridge",
    "Open World Transit": "Maple Ridge", "Starlight Cinema 12": "Sunvale", "Riverside Amphitheater": "Cedar Falls",
    "Ironport Film Studios": "Ironport", "Municipal Bank": "Maple Ridge", "Granite City Tech Hub": "Granite City",
    "Harbor Point Grand Hotel": "Harbor Point", "Starlight Events": "Ocean Bay", "Open World Air": "Granite City",
}
MALL_CITY = "Sunvale"
CINEMA = {"name": "Starlight Cinema 12", "city": "Sunvale"}

# ---------------------------------------------------------------------------
# Bank card with a fingerprint PIN.
# ---------------------------------------------------------------------------
FINGERS = ["Right thumb", "Right index finger", "Right middle finger", "Right ring finger", "Right little finger",
           "Left thumb", "Left index finger", "Left middle finger", "Left ring finger", "Left little finger"]
CARD_TRIES = 3


def new_city_life():
    return {"card": {"has": False, "number": "", "finger": "", "fails": 0, "locked": False, "purchases": 0},
            "pay_with": "cash", "rental": "", "owned_items": {}, "visits": {}, "concerts": [], "movies": [],
            "trips": [], "journal_answers": {}, "interviews": {"passed": 0, "failed": 0}, "messages_seen": 0,
            "buzz_note": ""}


def money_text(v):
    v = round(float(v), 2)
    return f"${v:,.2f}" if v != int(v) else f"${int(v):,}"


# ----- bank: any amount -----
def parse_amount(text):
    """Turn what the player typed ("250", "$1,200.50", "40.5") into dollars, or None if it is not a positive amount."""
    t = str(text).strip().replace("$", "").replace(",", "").replace(" ", "")
    if not t:
        return None
    try:
        v = round(float(t), 2)
    except ValueError:
        return None
    if v != v or v <= 0 or v > 1e9:
        return None
    return v


def _hist(bank, line):
    bank.setdefault("history", []).insert(0, line)
    del bank["history"][15:]


def bank_move(d, kind, amount):
    """kind: deposit (cash to checking), withdraw (checking to cash), save (checking to savings),
    unsave (savings to checking). Returns (ok, message)."""
    bank = d["bank"]
    if not bank.get("opened"):
        return False, "Open your bank account first. You need a place to live and a job."
    amt = parse_amount(amount)
    if amt is None:
        return False, "Type an amount of money, like 250 or 1200.50."
    src = {"deposit": ("money", d), "withdraw": ("checking", bank), "save": ("checking", bank), "unsave": ("savings", bank)}[kind]
    dst = {"deposit": ("checking", bank), "withdraw": ("money", d), "save": ("savings", bank), "unsave": ("checking", bank)}[kind]
    have = round(src[1].get(src[0], 0), 2)
    names = {"money": "cash", "checking": "checking", "savings": "savings"}
    if amt > have + 1e-9:
        return False, f"You only have {money_text(have)} in {names[src[0]]}."
    src[1][src[0]] = round(have - amt, 2)
    dst[1][dst[0]] = round(dst[1].get(dst[0], 0) + amt, 2)
    label = {"deposit": "Deposit", "withdraw": "Withdrawal", "save": "Moved to savings", "unsave": "Moved from savings"}[kind]
    sign = "+" if kind in ("deposit", "unsave") else "-"
    _hist(bank, f"{label} {sign}{money_text(amt)}")
    return True, (f"{label}: {money_text(amt)}. Cash {money_text(d['money'])}, checking {money_text(bank['checking'])}, "
                  f"savings {money_text(bank['savings'])}.")


# ----- bank card with fingerprint PIN -----
def issue_card(d, finger):
    bank, cl = d["bank"], d["city_life"]
    if not bank.get("opened"):
        return False, "Open your bank account first, then you can get a bank card."
    if finger not in FINGERS:
        return False, "Choose which finger to use as your fingerprint PIN."
    card = cl["card"]
    if not card.get("number"):
        card["number"] = "4" + "".join(random.choice("0123456789") for _ in range(15))
    card.update(has=True, finger=finger, fails=0, locked=False)
    _hist(bank, "Bank card issued with fingerprint PIN")
    return True, (f"Your bank card ending in {card['number'][-4:]} is ready. Your fingerprint PIN is your "
                  f"{finger.lower()}. Keep it secret. To pay by card, choose Bank card under Pay with.")


def card_pay(d, amount, finger, what):
    """Pay from checking with the bank card. The finger scanned must match the fingerprint PIN.
    Returns (ok, message)."""
    bank, card = d["bank"], d["city_life"]["card"]
    amount = round(float(amount), 2)
    if not card.get("has"):
        return False, "You do not have a bank card yet. Get one on the Bank and Phone tab."
    if card.get("locked"):
        return False, "Your bank card is locked after too many wrong fingerprints. Unlock it at the bank."
    if finger != card.get("finger"):
        card["fails"] = int(card.get("fails", 0)) + 1
        if card["fails"] >= CARD_TRIES:
            card["locked"] = True
            return False, "Fingerprint not recognized. Your card is now locked for safety. Unlock it on the Bank and Phone tab."
        left = CARD_TRIES - card["fails"]
        return False, f"Fingerprint not recognized. {left} {'try' if left == 1 else 'tries'} left before the card locks."
    if bank.get("checking", 0) + 1e-9 < amount:
        return False, f"Card declined. {what} costs {money_text(amount)} and checking has {money_text(bank.get('checking', 0))}."
    card["fails"] = 0
    card["purchases"] = int(card.get("purchases", 0)) + 1
    bank["checking"] = round(bank["checking"] - amount, 2)
    _hist(bank, f"Card purchase, {what}: -{money_text(amount)}")
    return True, f"Fingerprint accepted. Paid {money_text(amount)} by card. Checking {money_text(bank['checking'])}."


def unlock_card(d, finger):
    card = d["city_life"]["card"]
    if not card.get("has"):
        return False, "You do not have a bank card yet."
    if finger != card.get("finger"):
        return False, "The bank teller could not match that fingerprint. Try the finger you chose for your PIN."
    card.update(locked=False, fails=0)
    return True, "The bank teller checked your fingerprint and unlocked your card."


# ----- job interviews -----
def role_field(role):
    return role.get("field") or OLD_ROLE_FIELDS.get(role.get("id"), "general")


def role_category(role):
    return role.get("category") or OLD_ROLE_CATEGORIES.get(role.get("id"), "trades")


def interview_questions(role, rng=None):
    """Four multiple-choice questions for this job. Each: {q, options (4, shuffled), answer (index)}."""
    rng = rng or random
    bank = list(INTERVIEW.get(role_field(role), []))
    rng.shuffle(bank)
    picked = bank[:4]
    if len(picked) < 4:
        extra = list(INTERVIEW["general"])
        rng.shuffle(extra)
        picked += extra[:4 - len(picked)]
    out = []
    for q in picked:
        opts = q[1:5]
        order = list(range(len(opts)))
        rng.shuffle(order)
        out.append({"q": q[0], "options": [opts[i] for i in order], "answer": order.index(0)})
    return out


def grade_interview(questions, choices):
    right = sum(1 for q, c in zip(questions, choices) if c == q["answer"])
    return right, right >= 3


# ----- shopping -----
def all_stores():
    return [("mall", s) for s in MALL_STORES] + [("town", s) for s in TOWN_SHOPS]


def find_store(sid):
    return next((s for s in MALL_STORES + TOWN_SHOPS if s["id"] == sid), None)


def apply_item(d, store, item):
    """Give the player the item and its effects. Returns what happened, as words."""
    life = d["life"]
    cl = d["city_life"]
    key = f"{store['id']}:{item['name']}"
    cl["owned_items"][key] = cl["owned_items"].get(key, 0) + 1
    notes = []
    for stat in ("energy", "health", "mental"):
        if item.get(stat):
            life[stat] = max(0, min(100, life[stat] + item[stat]))
    if item.get("mental"):
        notes.append("You feel happier")
    if item.get("health"):
        notes.append("good for your health")
    if item.get("energy"):
        notes.append("more energy")
    if item.get("furniture"):
        furn = d["home"].setdefault("furniture", [])
        fid = "cl_" + store["id"] + "_" + item["name"].lower().replace(" ", "_")
        if fid not in furn:
            furn.append(fid)
        notes.append("delivered to your home")
    if item.get("care"):
        kids = d.get("children", [])
        for k in kids:
            k["care"] = max(20, min(100, int(k.get("care", 85)) + item["care"]))
        if kids:
            notes.append("your children love it")
    if item.get("drinks"):
        d["inventory"]["drinks"] = d["inventory"].get("drinks", 0) + item["drinks"]
        notes.append(f"{item['drinks']} drinks in your fridge")
    if item.get("gift"):
        d["inventory"]["gifts"] = d["inventory"].get("gifts", 0) + 1
        notes.append("saved as a gift you can give")
    return ", ".join(notes)


def order_food(d, venue, item):
    """Eat or drink something at a restaurant, bar or club. Returns words about it."""
    name, _price, about, energy, health, mental, alcohol = item
    life = d["life"]
    life["energy"] = max(0, min(100, life["energy"] + energy))
    life["health"] = max(0, min(100, life["health"] + health))
    life["mental"] = max(0, min(100, life["mental"] + mental))
    cl = d["city_life"]
    cl["visits"][venue["id"]] = cl["visits"].get(venue["id"], 0) + 1
    msg = f"{about}"
    if alcohol:
        inv = d["inventory"]
        inv["buzz"] = inv.get("buzz", 0) + 1
        msg += " Please do not drive after drinking. Take a taxi, a bus or the train."
        if inv["buzz"] >= 3:
            msg += " You have had enough for tonight. Have some water."
    return msg


# ----- travel -----
def travel_options(mode, here, cities):
    """Cities you can reach from here by this mode (plane and train only stop at some cities)."""
    stations = mode["stations"]
    if stations is None:
        return [c for c in cities if c != here]
    if here not in stations:
        return []
    return [c for c in stations if c != here]


def fare(mode, km):
    return round(mode["base"] + mode["per_km"] * km, 2)


def travel_minutes(mode, km):
    return max(10, int(round(km / mode["kmh"] * 60 + (45 if mode["id"] == "air" else 5))))


# ----- concerts and movies -----
def attend_concert(d, concert):
    life = d["life"]
    life["mental"] = min(100, life["mental"] + 15)
    life["energy"] = max(0, life["energy"] - 15)
    d["city_life"]["concerts"].append(concert["id"])
    del d["city_life"]["concerts"][:-50]
    return (f"You saw {concert['artist']} live at {concert['venue']}. {concert['about']} "
            f"The crowd cheered for an encore. What a night!")


def watch_movie(d, movie, snacks):
    life = d["life"]
    life["mental"] = min(100, life["mental"] + 10)
    life["energy"] = max(0, life["energy"] - 5)
    d["city_life"]["movies"].append(movie["id"])
    del d["city_life"]["movies"][:-50]
    s = (" You enjoyed " + ", ".join(x.lower() for x in snacks) + ".") if snacks else ""
    return (f"You watched {movie['title']}, a {movie['genre']} rated {movie['rating']}, {movie['minutes']} minutes. "
            f"{movie['about']}{s} Audio description and captions were available.")


# ----- the journal's 8 questions about your day -----
def journal_questions(d, earned=0.0, spent=0.0):
    """Eight multiple-choice questions about the player's day. Options reflect what really happened."""
    emp = d.get("employment", {})
    job = emp.get("role_title") if emp.get("hired") else ""
    spouse = d.get("spouse")
    kids = [k["name"] for k in d.get("children", [])]
    friends = d.get("friends", [])
    people = []
    if spouse:
        people.append(f"My spouse, {spouse}")
    if kids:
        people.append("My children, " + " and ".join(kids[:3]))
    if friends:
        people.append("My friends, like " + friends[0])
    people += ["My coworkers", "Mostly myself, and that was nice"]
    work = ([f"I worked as a {job} and it went well", f"Work as a {job} was busy and tiring"] if job
            else ["I am still looking for the right job"]) + ["I took the day off", "I drove deliveries on the road"]
    return [
        {"q": "How did your day go overall?",
         "options": ["Great, it was a wonderful day", "Good, mostly happy", "Okay, a normal day", "Hard, it was a tough day"]},
        {"q": "How was work today?" + (f" You are a {job}." if job else ""), "options": work[:4]},
        {"q": "What did you learn today?",
         "options": ["Something new at college or in a class", "A new skill at work", "Something about money and saving",
                     "Something about the people around me"]},
        {"q": "Who did you spend the most time with today?", "options": people[:4]},
        {"q": "What did you eat today?",
         "options": ["A meal at a restaurant", "Home cooking from my fridge", "Fast food or the food court", "Not much, I skipped meals"]},
        {"q": f"Today you earned {money_text(earned)} and spent {money_text(spent)}. How do you feel about your money?",
         "options": ["I saved more than I spent", "I only bought what I needed", "I treated myself today", "I need to make a budget"]},
        {"q": "What was the best part of your day?",
         "options": ["Work or school", "Time with family and friends", "A meal out, shopping, a movie or a concert",
                     "Resting at home or a trip to another town"]},
        {"q": "What will you do tomorrow?",
         "options": ["Work hard and earn money", "Study and learn", "Spend time with family and friends", "Rest and recharge"]},
    ]


JOURNAL_MENTAL = {0: 6, 1: 4, 2: 2, 3: 0}


def record_journal_answers(d, day, questions, choices):
    """Save the answers under the day, and return a short story of the day."""
    answers = [{"q": q["q"], "a": q["options"][c]} for q, c in zip(questions, choices) if 0 <= c < len(q["options"])]
    d["city_life"]["journal_answers"][day] = answers
    for old in sorted(d["city_life"]["journal_answers"])[:-60]:
        del d["city_life"]["journal_answers"][old]
    life = d["life"]
    life["mental"] = max(0, min(100, life["mental"] + 3 + JOURNAL_MENTAL.get(choices[0] if choices else 2, 0)))
    return " ".join(f"{a['a']}." for a in answers)


# ----- texting other players -----
MAX_MESSAGES = 400
AUTO_REPLIES = [
    "Hey! Great to hear from you.", "Ha, sounds fun! Want to meet at the diner later?", "I'm on a delivery right now, talk soon!",
    "Good luck at work today!", "Did you see the new movie at Starlight Cinema?", "Let's grab tacos at Casa Colibri sometime.",
]


def load_messages(path):
    try:
        with open(path) as f:
            msgs = json.load(f)
        return [m for m in msgs if isinstance(m, dict) and m.get("to") and m.get("from")]
    except (OSError, ValueError):
        return []


def save_messages(path, msgs):
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    tmp = path + ".tmp"
    with open(tmp, "w") as f:
        json.dump(msgs[-MAX_MESSAGES:], f, indent=1)
    os.replace(tmp, path)


def send_text(path, sender, to, text, regulars=(), now=None):
    """Send a text to another player. Town regulars (players made by the game) answer right away.
    Returns (ok, message, reply or None)."""
    text = " ".join(str(text).split())[:300]
    if not sender:
        return False, "Choose your player name first.", None
    if not to or to == sender:
        return False, "Choose another player to text.", None
    if not text:
        return False, "Type a message first.", None
    now = now or time.time()
    msgs = load_messages(path)
    msgs.append({"from": sender, "to": to, "text": text, "time": now, "read": False})
    reply = None
    if to in regulars:
        reply = AUTO_REPLIES[(len(msgs) + len(to)) % len(AUTO_REPLIES)]
        msgs.append({"from": to, "to": sender, "text": reply, "time": now + 1, "read": False})
    save_messages(path, msgs)
    return True, f"Text sent to {to}.", reply


def inbox(path, me, mark_read=True):
    """Texts sent to me, newest first. Marks them read."""
    msgs = load_messages(path)
    mine = [m for m in msgs if m["to"] == me]
    if mark_read and any(not m.get("read") for m in mine):
        for m in msgs:
            if m["to"] == me:
                m["read"] = True
        save_messages(path, msgs)
    return list(reversed(mine))


def unread_count(path, me):
    return sum(1 for m in load_messages(path) if m["to"] == me and not m.get("read"))


def conversation(path, me, other):
    return [m for m in load_messages(path) if {m["from"], m["to"]} == {me, other}]


# ----- map: places to live and work -----
PLACE_KINDS = [("all", "All places"), ("live", "Places to live"), ("work", "Places to work"), ("shop", "Shops and the mall"),
               ("eat", "Restaurants, bars and clubs"), ("travel", "Airport, train and bus stations"),
               ("fun", "Movies and concerts"), ("care", "Schools, hospital and doctors"), ("worship", "Churches")]


def places(homes, roles, cities):
    """Every place in Open World, as dicts: name, city, kind, about, tab (which tab to use there)."""
    out = []
    for h in homes:
        out.append({"name": h["name"], "city": h["city"], "kind": "live", "tab": "home",
                    "about": f"A home for sale, {money_text(h['price']) if h['price'] else 'your starter apartment'}. Buy it on the Home tab."})
    for r in RENTALS:
        out.append({"name": r["name"], "city": r["city"], "kind": "live", "tab": "map", "rental": r["id"],
                    "about": f"For rent, {money_text(r['rent'])} a month. {r['about']} Choose Rent and move in."})
    seen = {}
    for role in roles:
        emp = role["employer"]
        city = WORKPLACE_CITIES.get(emp) or next((c for c in cities if emp.startswith(c)), None) or MALL_CITY
        seen.setdefault((emp, city), []).append(role["title"])
    for (emp, city), titles in seen.items():
        out.append({"name": emp, "city": city, "kind": "work", "tab": "jobs",
                    "about": "Jobs here: " + ", ".join(titles) + ". Apply on the Jobs tab."})
    for s in MALL_STORES:
        out.append({"name": s["name"], "city": MALL_CITY, "kind": "shop", "tab": "mall",
                    "about": f"{s['kind']} store inside Open World Mall."})
    for s in TOWN_SHOPS:
        out.append({"name": s["name"], "city": "Maple Ridge", "kind": "shop", "tab": "store",
                    "about": f"{s['kind']} shop on Main Street. Shop on the Store tab."})
    for v in RESTAURANTS:
        out.append({"name": v["name"], "city": v["city"], "kind": "eat", "tab": "restaurants",
                    "about": f"{v['cuisine']}. Order on the Restaurants tab."})
    for m in TRAVEL:
        st = m["stations"] or list(cities)
        out.append({"name": m["name"], "city": st[0], "kind": "travel", "tab": "travel",
                    "about": f"{m['about']} Stops in: {', '.join(st)}."})
    out.append({"name": LIVESTOCK_MARKET["name"], "city": LIVESTOCK_MARKET["city"], "kind": "shop", "tab": "store",
                "about": "Buy chickens, ducks, rabbits, goats, sheep, pigs, honeybees, cows, alpacas and horses to start or grow your farm."})
    out.append({"name": CINEMA["name"], "city": CINEMA["city"], "kind": "fun", "tab": "fun",
                "about": "Twelve screens with audio description and captions."})
    for c in CONCERTS:
        out.append({"name": c["venue"], "city": next((x for x in cities if c["venue"].startswith(x)), "Cedar Falls"),
                    "kind": "fun", "tab": "fun", "about": f"Concert: {c['artist']} ({c['genre']})."})
    for city in cities:
        out.append({"name": f"{city} Community Church", "city": city, "kind": "worship", "tab": "church",
                    "about": "A quiet place to worship, pray and hear the church bells."})
    return out


def rent_place(d, rental_id):
    r = next((x for x in RENTALS if x["id"] == rental_id), None)
    if not r:
        return False, "Choose a place for rent first."
    h = d["home"]
    d["city_life"]["rental"] = r["id"]
    h["apt_rented"] = True
    h["rent_due"] = r["rent"]
    h["rental_name"] = r["name"]
    h["rental_city"] = r["city"]
    return True, (f"You signed the lease for {r['name']} in {r['city']}. Rent is {money_text(r['rent'])} a month, "
                  "paid on the Bank and Phone tab. You now live here.")


# ---------------------------------------------------------------------------
# 2.13.0: the Willow Farm Livestock Market. Buy farm animals any time; if you have no farm yet,
# your first animal comes with a ready Starter Farm.
# ---------------------------------------------------------------------------
LIVESTOCK_MARKET = {"name": "Willow Farm Livestock Market", "city": "Willow Farm"}
STARTER_FARM = {"price": 2500, "city": "Willow Farm", "fields": 2,
                "about": "two acres of pasture, a red barn, a chicken coop, fences and two small crop fields"}


def finished_farms(d):
    return [b for b in d.get("builds", []) if b.get("kind") == "farm" and b.get("done")]


def start_starter_farm(d, animal_ids, now=None):
    """Make a finished small farm at Willow Farm, ready for animals. Returns the new farm."""
    name = f"{(d.get('driver') or 'My').split()[0]}'s Starter Farm".replace("My's", "My")
    b = {"id": f"starter_farm_{int(now or time.time())}", "kind": "farm", "name": name, "city": STARTER_FARM["city"],
         "size": "small", "stage": 6, "done": True, "starter": True, "fields": [None] * STARTER_FARM["fields"],
         "animals": {a: 0 for a in animal_ids}, "collected": now or time.time()}
    d.setdefault("builds", []).append(b)
    return b


def buy_livestock(d, animal, animal_ids, start_farm=False, now=None):
    """Put a bought animal on your farm (the first finished farm). Returns (farm, message).
    The caller takes the money first: the animal's price, plus the Starter Farm when start_farm is True."""
    farms = finished_farms(d)
    note = ""
    if not farms:
        if not start_farm:
            return None, "You need a farm first. Choose to start a Starter Farm, or build one on the Build tab."
        farm = start_starter_farm(d, animal_ids, now)
        note = (f"You started {farm['name']} at {STARTER_FARM['city']}: {STARTER_FARM['about']}. ")
    else:
        farm = farms[0]
    farm.setdefault("animals", {})
    farm["animals"][animal["id"]] = farm["animals"].get(animal["id"], 0) + 1
    n = farm["animals"][animal["id"]]
    return farm, (f"{note}Your new {animal['name'].lower()} is settling in at {farm['name']}. "
                  f"You have {n} {animal['name'].lower()}{'s' if n > 1 else ''} there. "
                  f"Collect and sell {animal['product']} on the Build tab.")


def merge_into_game(game):
    """Add the new majors and jobs to the game's own lists (only once)."""
    have = {m["id"] for m in game.COLLEGE_MAJORS}
    game.COLLEGE_MAJORS.extend(m for m in MAJORS if m["id"] not in have)
    have = {r["id"] for r in game.EMPLOYMENT_ROLES}
    game.EMPLOYMENT_ROLES.extend(r for r in ROLES if r["id"] not in have)
