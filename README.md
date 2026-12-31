# Open World

Developers: Carol and Josh (jhdrummer3). Copyright (C) 2026 Carol and Josh (jhdrummer3).

## New in 2.42.0: AI Work, and an energy meter

- AI Work (Ctrl+Y), one tab for everything the bots and Sona AI do. It has five tabs inside: Worker Bots, Cleaner Bots, AI Helicopters (Ctrl+Shift+H), Vehicle Delivery, and Missions and Achievements. Under Missions and Achievements, send a worker bot to do your daily missions, your daily achievements, or the mission you started. It does one thing every five minutes, also while the game is closed (up to 12 things), and you get the rewards. While it does this it earns no shift pay. Only you can make friends and collect your Daily Streak.
- An energy meter is now at the top of the screen, and the game reads it whenever you are too tired.

## New in 2.41.0: the game speaks for itself, touch reading, and robot voices

- Self-voicing: the game reads every button, list, box, tab and message with its own voice, with no screen reader. Turn it on or off in Settings, or with F7. F3 reads the words on the screen, F4 repeats the last message, and Control stops the voice.
- Screen reader speech: a separate switch in Settings that sends the game's messages to your screen reader (Orca or Linda) or not. Speak game messages when self-voicing is off is a third switch, for messages only.
- Touch reading, for blind players on a touchscreen without a screen reader: tap with three fingers to turn it on or off. Slide a finger to hear what is under it, double tap to press it, swipe right or left for the next or previous thing, up or down to change a value or scroll, and with two fingers for the next or previous tab. Tap with two fingers to stop the voice.
- Every robot talks in a voice of its own: the worker bots, the cleaner bots, and the robot car and drone that bring your food. The recordings are made with Piper: Kristin and LJSpeech (LibriVox recordings, public domain) and Joe (CC0).

## New in 2.41.0: AI helicopters and vehicle delivery

- AI Helicopters and Vehicle Delivery, on the AI Work tab (Ctrl+Shift+H): buy Hopper, Skye, Atlas or Nova, helicopters that fly themselves to any city, also with cargo for pay.
- Sona AI delivers 48 vehicles: buy one, or try it for three days. It drives itself to you, a cargo helicopter brings it, or you pick it up. Return a bought vehicle within seven days for all of its price, or return or buy the one you try. Food can come by AI helicopter too.
- The helicopter sounds are real recordings from BigSoundBank (CC0).

## New in 2.41.0: worker bots and cleaner bots

- Worker Bots and Cleaner Bots, on the AI Work tab (Ctrl+Y on the computer). Six worker bots earn money for you: hire one for a day, or buy it to keep. A shift takes 15 minutes, also while the game is closed. After 8 shifts the bot waits: collect the pay and it goes out again.
- Three cleaner bots look after your apartment or houses: Dusty the Floor Bot, Suds the Kitchen and Bathroom Bot, and Polly the Whole-Home Bot, who takes care of all of your homes at once. Choose which home each one looks after, or have it clean right now.
- Homes now slowly get dusty. The Home tab says how clean your home is.

## New in 2.40.0: elevators and visitors at your door

- The Starter Apartment, the Ironport Loft and the Granite City Penthouse have elevators. Going home, you ride up to your floor, with the real sounds of the doors, the ride and the ding. On the Home tab, ride to the other floors: the lobby, the laundry room, the rooftop garden, the fitness center and more. The Ocean Bay Mansion has a private elevator.
- While you are home, neighbors and people from town knock or ring the doorbell, offering food, work and services: pizza, tacos, groceries, a moving job, babysitting, a recruiter with a job, cleaning, repairs, lawn care and more. Answer the door, then take the offer or say no thanks. Turn visitors off in Settings.

## New in 2.39.0: buy your first apartment, and payment plans

- Rent the Starter Apartment as before, or buy it outright for $25,000, with no more rent.
- Buy the apartment or any house with a payment plan: 10 percent down, move in at once, then 24 monthly payments with a 6 percent finance charge.
- Payments come out by themselves when due, from checking or else cash. Pay early or pay off the rest on the Home tab, or with Make a Home Payment on the Bank and Phone tab.

## New: church, family and joint banking

- Visit a church in your town to worship and pray. Worship plays the church bells and improves mental health.
- Use the Family and Joint Banking tab to see your spouse, children and household balance, care for children, and transfer joint funds to checking.
- The new tabs are available from the notebook; Alt+7 opens Family and Joint Banking and Alt+8 opens Church.

Primary owners: Carol Weeks and Joshua Hildebrand.

An accessible open-world driving and life game for Linux (NixOS) written in Python and GTK3.
Start with $50,000 minimum starting cash ($50,467.49 after starter grant) and your own SkyRunner Prop Plane right away, rent your Starter Apartment ($350 a month) or buy it ($25,000), buy any of 14 houses, or buy the apartment or a house with a payment plan (10 percent down, then 24 monthly payments that come out by themselves) (every home includes a full-size kitchen with a Coffee Pot and Fridge, plus a Biometric Fingerprint Smart Lock on every front door), shop and buy groceries at the Mall, train and battle opponents in the Combat Arena & Gym, get hired at a job on the Job Board before opening a Municipal Bank Account, buy in-game flip phones and smartphones to call/text/use mobile banking, scan your fingerprint to unlock and lock your front door before heading out, drive trucks, Chevy Camaro, Ford F-150, and Corvette Stingray, fly between towns or run Air Cargo flights, pass slower traffic cleanly, break into, hotwire, and steal street vehicles, face police chases with handcuffs, serve time or pay bail in Jail, stand trial before a judge in the Courthouse, furnish your homes from the Store, smoke and drink, make friends, buy a marriage license, and get married to in-game players.

Made for **blind and sighted players**:

- Every control is on the keyboard.
- A live engine sound rises with your speed and clunks when it changes gear.
- Parking-sensor beeps warn about traffic ahead. They get faster and higher as you get closer.
- Knocks on the left or right speaker mean a car is beside you.
- Spoken alerts (espeak-ng) for road signs, speed cameras, fuel stations, roadworks and the depot.
  Every message also goes to a status line that screen readers such as Orca can read.
- Number keys 1–7 tell you your speed, fuel, distance, traffic, time, the next sign, and damage and money.
- Auto brake assist, large text and high contrast options.

## Install on any Linux

    curl -fsSL https://raw.githubusercontent.com/jhdrummer3/open-world/main/scripts/build-linux.sh | bash

Or, in a copy of this repo: `bash scripts/build-linux.sh`. With Nix (Sona, NixOS) it builds with Nix. Elsewhere it needs python3 with GTK 3, GStreamer and numpy, and tells you the install command if they are missing. Your saved game is kept.

## Features

- 14 towns (including Ocean Bay, Snowpeak, Willow Farm, and Desert Springs). Drive your own car to work, the gym, the mall and more.
- Everyday cars, pickups and sports cars, engine, fuel tank and eco upgrades, and over a dozen homes across the map.
- Speed zones, speed cameras and fines, roadworks with lane closures, rain and night driving.
- Fuel stations on the road, roadside rescue if you run dry, damage and repairs.
- Jobs with interviews, an in-person bonus, work from home, a career stats page and a map.
- Over 160 spatial stereo sound effects (including modern 2021–2026 CC0/Public Domain recordings): engines, gear changes, indicators, horn, air brakes, crashes, camera flash,
  low-fuel alarm, refuelling, seamless constant building interiors, home rooms, weather, and town natural scapes, biometric fingerprint smart door locks, Mall & grocery checkout, Coffee Pot & Fridge, Plane startup/takeoff/cruise/landing, Combat Arena punches/kicks/blocks/whooshes/bell/cheer, page transitions, and delivery tunes.

## New in 2.36.0: Daily Goals, Daily Missions and Daily Achievements

- Daily Goals tab (Ctrl+Shift+G on the computer): today's three goals, your goal streak (days in a row with every goal done) and the last 7 days.
- Daily Missions tab (Ctrl+Shift+M): three new missions every day, such as Gig Hustle, Healthy Day or Dinner Guest. They all run at once, so there is nothing to start: just play. Finish all three in one day for a $25,000 bonus.
- Daily Achievements tab (Ctrl+Shift+A): four new achievements to earn every day, such as Gym Hero, Master Chef or Jack of All Trades. Earn all four in one day for a $15,000 bonus.
- Everything starts over at midnight. The phone gets the same goals, missions and achievements as the computer on the same day.
- Fixed: the first thing you did after midnight did not count for that day's goals.

## New in 2.35.1: missions fixed

- Road Warrior: the Quick drive now counts as a drive. Before, only the full drive counted.
- Social Butterfly: every new friend now counts, also friends who accept your request and friends you add yourself. Before, only requests you accepted counted, so the mission could get stuck.
- Healthy Life on the phone: a cooking class or a dish now counts once, not twice.

## New in 2.35.0: cooking classes in the Kitchen

- The Kitchen tab (Alt+X on the computer) has cooking classes: Baking with Chef Marie, Italian Cooking with Chef Marco, Grilling and Barbecue with Pitmaster Earl, Mexican Cooking with Chef Lupe and Asian Cooking with Chef Lin.
- Each cuisine has three classes, Beginner, Intermediate and Advanced, cooked along one step at a time with real kitchen sounds.
- Every class you pass adds a dish you can cook any time, such as chocolate chip cookies, homemade pizza or smoked ribs. Buy the ingredients, cook it step by step, eat a plate, and the leftovers go in your fridge.

## New in 2.34.1: crocheting and four more crafts

- Crocheting is now its own craft at the Craft Center, taught by Aunt Lucy: crocheted coasters, a crocheted teddy bear and a granny-square blanket.
- Knitting with Grandma Rose now ends with a cozy knitted sweater.
- Four more crafts: embroidery and cross-stitch, macrame, scrapbooking and card making, and origami. Fifteen crafts in all.

## New in 2.34.0: the Craft Center

- New Craft Center (Ctrl+I on the computer): learn ten crafts, knitting and crochet, woodworking, pottery, painting, jewelry making, sewing, candle making, leatherworking, soap making and quilting, each with its own teacher.
- Every craft has three classes, Beginner, Intermediate and Advanced, done one step at a time with real sounds.
- Every class you pass lets you make a new project, such as a birdhouse, a glazed mug or a silver ring. Buy the materials, make it step by step, and it goes on your craft shelf. Sell everything on your shelf at the craft fair.
- Crafts count for daily goals, a new mission (The Maker) and two new achievements (Crafty and Artisan).
- New sounds, real recordings from BigSoundBank (CC0), uncompressed 24-bit 48 kHz: a sewing machine, scissors, a match, sanding and an anvil.

## New in 2.33.1: a black Pontiac Trans Am

- Everyone now owns a black 1977 Pontiac Firebird Trans Am with gold pinstripes, a gold firebird on the hood, T-tops and a 6.6 litre V8. It is in your Garage; choose it to drive it. It has its own real engine sound.

## New in 2.33.0: goals, missions, stories, Sona AI food delivery, rooms and visitors

- New tab Goals, Missions and Story (Ctrl+D on the computer): three daily goals every day with rewards, missions with several parts, an achievement board with 26 achievements, and story lines. Follow a built-in story (New in Town, Food Empire, Fresh Start), where some chapters let you choose what happens next, or write your own story chapter by chapter and play it.
- Sona AI food delivery on the Food Delivery tab: type what you feel like eating, pick a budget, and Sona AI picks the meal and says why. A self-driving robot car or a delivery drone brings it. It can also order by itself when you get very hungry.
- Food comes to your front door. While it is on the way you hear each step (order accepted, cooking, picked up, almost there). Then the doorbell rings; answer the door (Ctrl+R on the computer) and you are told your order was successful, and you get your food. Away from home, the driver finds you.
- Every home has bedrooms and bathrooms, more in bigger homes, and the grandest homes have a dining room, home theater or game room. New tab Rooms, Front Door and Visitors (Ctrl+R): walk into any room and nap, shower, brush your teeth and more.
- Invite a friend over and hear each step until they knock. Answer the door, then chat, watch TV, share a snack, play a board game, listen to music or give a tour of your home. Now and then a friend drops by on their own.
- New sounds, uncompressed 24-bit 48 kHz from BigSoundBank (CC0): a delivery drone, a doorbell and a door knock.

## New in 2.32.1: the central server is its own program

- The central server now comes from its own program, [Open World Central Server](https://github.com/sona-groop/open-world-central-server). The game's Server tab says so, and the NixOS module moved there.

## New in 2.32.0: host it yourself, or use the central server

- At the top of the Server tab (Ctrl+H), **How do you want to play?** has four choices:
  - **Play on my own**: no server.
  - **Host a server on my computer**: your computer is the server, and others join with its address.
  - **Connect to the central Open World server**: play with everyone there, without hosting anything.
  - **Join a friend's server**: type the address your friend gives you.
- The game remembers the choice and plays that way every time it starts. If the central or friend's server cannot be reached, it tries again every minute.
- The central server's address goes in **Central server address** on the Server tab. A built-in address can be set in `ow_net.py` (`CENTRAL_SERVER`) or with the `OPEN_WORLD_CENTRAL_SERVER` environment variable.

### Running the central server

The central server is its own program: **[Open World Central Server](https://github.com/sona-groop/open-world-central-server)**. Whoever has it can host the central server: open it, press **Start the server**, and give players the address it says. It also has a NixOS module for running it on an internet server.

## New in 2.31.0: host your other apps and games too

- The Server tab has a list called **Apps and games to host**. It shows every app on this computer with a web version (a `www`, `web` or `mobile/www` folder with an `index.html` in `~/Projects`), named from its page title. Check the ones to host; Space checks or unchecks. **Add a folder** hosts any other web app.
- While the server runs, the checked apps are listed on its web page under "Apps and games on this server", each at `/apps/NAME/`. Sounds and music can be streamed in parts, so they play on phones too.
- Every app keeps its own saved progress: the server gives each app's saved data its own name, so two apps that both save "settings" do not mix.
- **Always Talking With Sona** has its own server, so it is shared on port 8471. Open World starts it if it is not running, and passes other computers through to it.
- Without the game: `open-world-server --apps-in ~/Projects` hosts every web app it finds there, and `--app FOLDER` hosts one folder.

## New in 2.30.0: play together on a server

- A server is built into the game. On the new **Server** tab (Ctrl+H), press **Start hosting**. The game says the address others type to join, and can copy it.
- Others type that address in **Server address to join** and press **Join**.
- Everyone on the server sees who is online on the Friends tab and hears when someone comes online. Texts on the Bank and Phone tab go to the other person's computer. Friend requests go to the real person, who accepts or declines them.
- The server has a web page made for screen readers and for sighted people: players online, everyone who joined, and how to join. It updates by itself without moving your place, and says who came online.
- It can also run on a computer with no screen, for people anywhere on the internet:

      open-world-server --port 8475 --name "Maple Ridge Server"

  Add `--address http://your.server.name:8475` so the web page shows the right address.
- Your game, money and things stay on your own computer. The server only keeps your player name, city, vehicle, what you are doing, your texts and friend requests. Each name can be used by one person on a server.
- The host's firewall must let the port (8475) in.

## New in 2.29.5: no more crashes in the mall

- Every sound effect used to stay in memory after it finished, keeping two open files. After about 500 sounds (a walk past the mall's shop bells) the game ran out of open files and crashed. Finished sounds are now freed.

## New in 2.29.4: work at the Vape Shop

- The Vape Shop tab has its own work section: get hired as a Sales Associate or Manager, then press Work a shift and do it step by step (unlock, check IDs, help customers, ring up sales, restock, count the register).

## New in 2.29.3: Aqua Sona, water filtration

- Aqua Sona is now a water filtration company, with three jobs: Remote Water System Technician, Water Filtration Installer and Water Filtration Service Technician.
- Work from home: on the Home Office tab (Ctrl+O), or Work from home on the Aqua Sona tab. Answer customers' video calls, repair their systems remotely and help them set up new ones.
- Work in person: Work in person on the Aqua Sona tab (the van takes you to the customer to install a system, change the filters and test the water), or drive to work from the Work Day tab for the in-person bonus.
- If you had the pool or spa job from 2.29.0, you are now a Water Filtration Service Technician.

## New in 2.29.2: no more freezes in the stores and shops

- Walking through the stores and shops quickly could freeze the game. Every shop you walked into started a new sound, each with its own connection to the computer's sound system, and they piled up: up to 273 at once in a walk through every store.
- Now at most 12 sounds play at once (the oldest stops), the same sound is not started again within a tenth of a second, and changing departments no longer rings the shop bell twice. Walking through all 188 mall stores is twice as fast.

## New in 2.29.1: jobs at the Vape Shop and the coffee shops

- The Jobs tab (Alt+J) has a new group: Vape Shop and coffee shops.
- The Vape Shop: Vape Shop Sales Associate and Vape Shop Manager. The interview asks about checking IDs and helping customers.
- A job at every coffee shop: Coffee Shop Shift Leader and Coffee Shop Barista (Maple Ridge Coffee House), Coffee Roaster (Copper Kettle Roastery), Espresso Barista (Lighthouse Espresso Bar), Tea and Coffee Server (Blue Heron Tea and Coffee), Night Shift Barista (Night Owl Coffee) and Bakery Cafe Baker (Sugar Pine Bakery Cafe).
- No degree needed. Pass the interview, then work your shifts on the Work Day tab.

## New in 2.29.0: Aqua Sona and Sona Cleaning Services

- A new tab next to the Home Office: Aqua Sona and Sona Cleaning Services (Ctrl+U). Aqua Sona cleans pools and hot tubs. Sona Cleaning Services cleans homes and offices.
- Five cleaning jobs: Pool Cleaning Technician and Hot Tub and Spa Cleaner at Aqua Sona; House Cleaner, Office Cleaner and Cleaning Crew Leader at Sona Cleaning Services. No degree needed.
- Press Get hired for a short interview about cleaning safely. Then press Work a cleaning shift: the company work van picks you up, and you skim, scrub, sweep and vacuum one key press at a time, with real sounds.
- The cleaning jobs are also on the Jobs tab, in their own category, and in the online job search on the Home Office tab.

## New in 2.28.2: cook for yourself and your family

- The Kitchen tab (Alt+X) now has Cook for Yourself and Your Family, like working in your own kitchen at home. Inside at home, press Who is hungry: you, your spouse or one of your children (one year and older) asks for something.
- Press Make it to buy the groceries, cook it with a key press for each step, and press H to bring it to the table. Careful cooking earns stars. Food you make for yourself fills you up and gives you energy; food for your family makes them and you happier, and raises your children's care.
- Buy appliances (espresso machine, cocoa maker, griddle, blender, baking set, soup pot) for more dishes, and comforts (spice rack, kitchen radio, window herb garden, family dining table) that make every meal happier. Children under 13 never get coffee.
- This replaces the cafe counter from 2.28.0. Saves keep their appliances and stars, and money spent on cafe decorations is given back. It is our own game, not a copy of any other.

## New in 2.28.1: no more freezing

- After almost every action the game rebuilt every list in the window, over 1,100 lines, and told the screen reader about each one. That could freeze the game, most often in the Mall. Now only the lines that change are updated (0 lines on a normal refresh, and about 0.1 seconds instead of 0.5), and lists keep your place after you buy something.

## New in 2.28.0: coffee shops, flea markets and antique stores

- New Coffee Shops tab (Ctrl+J on the computer): six coffee shops in town, each with its own menu of eight drinks and snacks. Each shop has a punch card: the tenth thing there is free. Drinks wake you up, treats make you happier, and food fills you up.
- New Flea Markets and Antique Stores tab (Ctrl+B on the computer): two flea markets with six vendors each and three antique stores with four dealers each, 26 sellers and 192 things, every one with its own name, found nowhere else in the game. Make an offer once on each thing; some sellers come down, and some keep their prices firm. Antiques are one of a kind: once you buy one, it is sold. Furniture goes to your home, and jewelry and toys are saved as gifts.

## New in 2.27.1: studio-quality sounds

- Open World now plays sounds at studio quality: 24-bit, 48,000 Hz, uncompressed. The vape hit and the Vape Shop background were made again at that quality, straight from the original recordings, and the Vape Shop now has a real coffee shop recording behind it.

## New in 2.27.0: the Vape Shop

- New Vape Shop tab (Ctrl+V on the computer): buy a disposable vape, a pod vape or a box mod, and flavor pods or bottles of e-juice in 8 flavors.
- Buying a vape replaces smoking: K, and Have a Vape on the Home tab, take a vape hit with its own sound instead of lighting a cigarette. You can switch back to cigarettes on the Vape Shop tab, and back again.

## New in 2.26.0: the Gas Station and a cab to work

- New Gas Station tab (Ctrl+G on the computer): fill up or charge, buy beer, potato chips, a candy bar, cigarettes and a lighter, and play scratch-off lotto tickets ($2, $5 and $10, top prize $1,000,000). Real, uncompressed sounds: the station, a beer bottle opening, the chip bag and the crunch, the candy wrapper, the lighter and the scratch.
- Take a cab to work from the Home Office tab: a Yellow Cab honks at your door and drives you to work, and the in-person bonus counts. The Yellow Cab is also one of the rides on the Food Delivery, Uber and Lyft tab.

## New in 2.25.1: real fight sounds and Brass Knuckles

- The Fighting and Combat sounds were made again from real recordings (punches, kicks, blocks, a knockout with a body fall, the boxing bell, the crowd and the arena background), uncompressed, so nothing sounds muffled. The crowd reacts to a Combo Finisher.
- New Brass Knuckles in the combat gear: plus 6 on every punch, and every punch rings with metal.

## New in 2.25.0: electric vehicles and a marketplace

- New Electric Vehicles and Marketplace tab (Ctrl+E).
- Buy, drive and sell 8 electric vehicles: Tesla Model 3, Tesla Model Y, Chevy Bolt EV, Nissan Leaf, Ford Mustang Mach-E, Ford F-150 Lightning, Hyundai Ioniq 5 and Rivian R1T. Each has its own electric motor sound. Electric vehicles charge at a charging station, for less than gas.
- The Marketplace: sell what you own for extra cash. Vehicles, extra homes, boats, bikes, furniture, mall and shop items, combat gear, and playroom and nursery things. Vehicles, homes and boats sell for 60 percent of their price; everything else for half. You cannot sell the vehicle you drive or the home you live in.
- Fixed: the self-driving car now only goes through a yellow light when it is clear of the crossing before the light turns red, so it no longer gets red light fines.
- The 1968 Corvette that comes with a home now has its 427 V8. On the Garage tab you can convert it to electric, step by step, and put the V8 back the same way.

## New in 2.24.1: car sounds, the job application fix, and a 1968 Corvette

- The Chevy Camaro, Cadillac DeVille, Dodge Viper, 1967 Chevy Impala and Chevy Nova each have their own real engine recording (start and drive, and an engine loop), uncompressed WAV. The Food Delivery, Uber and Lyft tab has its own background sound, like the other tabs.
- Fixed: applying for jobs on the Home Office computer did not work, because "Press O" never reached the game. The step line could not take the keyboard focus. Now it can, and while a step-by-step task runs, its keys work anywhere on that tab. This fixes every step-by-step task: the mechanic, the kitchen, work from home and more.
- Buy a home and a navy blue 1968 Chevy Corvette Stingray comes with it, first in your Garage, with no engine. Build its 427 big-block V8 yourself in 12 steps on the Garage tab, each with its own sound, then drive it.

## New in 2.24.0: food delivery, Uber and Lyft, and free cars

- Everyone has a Driver's License and a CDL, so the Driving School tab is gone. The boating and ship captain tests are still at the Marina.
- New Food Delivery, Uber and Lyft tab (Alt+L):
  - Order food from 12 delivery restaurants: pizza, Chinese, tacos, burgers, sushi, fried chicken, Italian, Indian, subs, breakfast, desserts and salads. It comes to your door and fills you up.
  - Book an Uber (UberX, Uber Comfort, Uber Black) or Lyft (Standard, XL, Lux) ride to work, home, the gym, the mall and more.
  - Optional job: drive for Uber or Lyft, or deliver food for Uber Eats. No interview. Every trip drives itself: Take a trip to hear the whole drive, or Quick trip. You earn the fare and a tip, and riders rate you.
- Everyone gets a Chevy Camaro, a Cadillac DeVille, a Dodge Viper, a 1967 Chevy Impala and a Chevy Nova in the garage, parked at home. Old saves get them too.

## New in 2.23.0: every drive drives itself

- There is no manual driving any more. Trips to work, home and other places, the driving school lessons and the CDL road test all drive themselves from start to destination.
- Your vehicle keeps to the right lane and the speed limit, stops at red lights, slows down for traffic ahead, pulls in for fuel when the tank is low, and stops when you arrive. You still hear the road, the signs and the traffic.
- On the Drive tab, press Drive there (D) to hear the whole drive, or Quick drive (A) to get there in a few seconds (it was called Easy drive). K and H still drive to work and home with every step done for you, and now the car drives itself on the road.
- The number keys still tell you speed, fuel, distance, traffic, time, the next sign and damage. P pauses. The arrow keys, Space, X and R no longer drive.

## New in 2.22.0: a different mall, and Christmas at the mall

- Every one of the 160 mall stores now sells its own 40 products (6,400 different products in all). The 4 stores in each department each have a specialty, for example budget basics, everyday favorites, premium, and designer luxury. The shop chooser says each store's specialty.
- New Touch and Tone Blind Living Store: 200 products only for blind and low vision people, in 10 kinds, 20 of each: fun and games, toys for children, sports and fitness, smart home and talking gadgets, kitchen and laundry, getting around and travel, reading and braille, crafts and music, beauty and health, and guide dogs, pets and gifts. None of them are the same as the 160 at Bright Path. Find it in the Blind and low vision products department.
- The Velvet Rose adults-only boutique still has its 40 products (18 and over).
- Mall sounds: a new 45 second mall background made from real recordings: shoppers talking in a big indoor hall, the escalator, the coffee shop, cash registers, high heels, a store door chime, the fountain and children laughing. "Walk around the mall" (Alt+O) plays them one at a time and says what you hear.
- Christmas at the mall (November 20 to January 6, or always, or never, in Settings): the mall is decorated, and Christmas carols play in the background on the Mall tab. "Look at the decorations" goes around the mall: the 30 foot tree, the toy train, Santa's Workshop, the garland, the candy cane escalators, the store wreaths, Gingerbread Lane, the nativity and more. Visit Santa ($15 photo), give to the bell ringer, and have a gift wrapped. "Which carol is playing?" (Alt+P) says the song.
- Holidays at the mall: choose the holiday in the "Holiday at the mall" box on the Mall tab or in Settings: Automatic (by the calendar), New Year's, Valentine's Day, St. Patrick's Day, Easter, Fourth of July, Halloween, Thanksgiving, Christmas, or No holiday. Each has its own decorations to hear about, its own mall sounds (a haunted house door and a witch's laugh, a crackling fireplace, fireworks, party horns, birdsong and more), its own music, and its own activity: count down to the New Year, buy a red rose, look for a four-leaf clover, the Easter egg hunt, watch the fireworks, trick-or-treat at the stores, and give to the food drive. "Which song is playing?" (Alt+P) says the song.
- All music is now uncompressed WAV: the carols, the new holiday songs and the 42 background songs for the tabs (remade from the composer's files). The phone and iPhone versions keep the background songs as Ogg, because uncompressed they would be too big for GitHub.

## New in 2.20.0: stores, Car Dealership, Playground, Day Care, School for the Blind

- 160 more mall stores (40 departments, 4 stores each), each with 40 products; 8 more Main Street shops; every older shop now has 40 products. Department and Color choosers when you shop.
- Bright Path Blind and Low Vision Shop: 160 products in 8 categories. Velvet Rose Adult Boutique (18 and over): 40 items.
- Car Dealership: 40 vehicles, including four wheelers and off-road vehicles, each with its own real recording and engine sound, in 20 colors.
- Playground and Park: swings, slides, merry-go-round, seesaw, picnic tables and more; "Listen to my children"; rent or buy a bicycle and ride the park bike path.
- Day Care, a Nursery and a Playroom at home, and the School for the Blind with a Guide Dog School.
- Pregnancy with one baby, twins, triplets or quadruplets. Josh is an offline player. Closet descriptions and sounds.
- 110 new uncompressed 44.1 kHz WAV sounds made from real recordings (BigSoundBank, CC0).

## New in 2.19.0: Closet and Put Things Away

- The Home tab now has three tabs: My Home, Closet and Put Things Away.
- Closet (Ctrl+L): 12 starter outfits and 8 pairs of shoes, plus every outfit and pair of shoes you buy. Choose, then Get dressed.
- Put Things Away (Ctrl+P): everything you buy goes in your shopping bags. Put each thing where it belongs (18 places: fridge, pantry, closet, shoe rack, dresser, jewelry box, bathroom and medicine cabinets, bookshelf, desk, toy box, kids' dresser, garage shelves and more), pick your own place, or put it all away at once. Look inside any place, or take something back out.
- New real recordings: a wooden drawer opening and closing, and a cupboard door (BigSoundBank, CC0, uncompressed WAV).

## New in 2.18.0: music, Work Day and Children

- Music in every tab, from calm piano in the Library to arcade tunes in the Arcade. Turn it off or on with Ctrl+M or in Settings, where there is also a music volume. No music plays while you drive or listen to an audiobook.
- Every concert plays its own style: country at the country concert, jazz at the jazz club, and rock, pop, gospel, classical, hip hop and Latin too. Hear a 15 second preview first, and leave early with Leave the concert.
- Every song is an uncompressed 44.1 kHz WAV (since 2.22.0; it was Ogg Vorbis before), and so is every sound effect, including 9 new real recordings.
- Every tab plays its own sound when you open it, and every choice in every category list plays a fitting sound.
- Work Day tab (Ctrl+W): Drive to work and Drive home do the whole trip, from the front door to walking inside. Start shift clocks you in; End shift clocks you out and pays you.
- Children tab (Ctrl+K): opens when you start your family. Feed, bathe, read, play, go to the playground, pack the school bag, help with homework, or sing a lullaby.
- Friends tab: a list of every player, online and offline, with when each one was last seen.

### Music credits

Music by Kevin MacLeod (incompetech.com), licensed under Creative Commons: By Attribution 4.0 License, http://creativecommons.org/licenses/by/4.0/ . The song list is in sounds/SOURCES.md.

## New in 2.17.3: the plane is at the airport

- The Plane tab is now part of the Airport, Plane, Train and Bus tab. Buy a ticket for a plane, train or bus at the top, or fly your own SkyRunner Prop Plane from the hangar further down. On the computer, Alt+2 opens it, and Alt+P still works too.

## New in 2.17.2: a sound for every tab

- Every tab now has its own real background sound: a quiet street on Drive, a fireplace on Daily Streak, a maternity hallway on Pregnancy, pencil and clock on the Daily Journal, a home with children on Family, a church square on Church, a town square with a fountain on Town Plaza, a garage on Mechanic, a quiet office on Home Office, and quiet rooms for Notifications, Stats, Settings, Help and the Library (the audiobook takes over while it plays).
- Choosing a section inside a tab plays a fitting sound: each job category, each place to drive to, each meal in the Kitchen, and each car in the Mechanic.
- 16 new real recordings, all 44.1 kHz uncompressed WAV.

## New in 2.17.1: driving to and from work, engines and animals

- One-tap Drive to work and Drive home: every step is done for you, in order, with its sounds: walk out, get in, start the engine, then drive. On the computer, press K or H on the road.
- Engines play in full now. Before, a filter cut off the high sounds and made engines sound muffled.
- New real engine recordings: a gasoline sedan and a diesel minivan, each with its own start, idle and engine-off sound.
- More real animal recordings: dogs, a cat, a horse, a cow, a sheep, a goat, hens and a rooster, ducks and rabbits. The game picks a different one each time.
- Every sound is still 44.1 kHz uncompressed WAV.

## New in 2.17.0: Daily Life

- No more truck deliveries or CDL trucking. The delivery job board, the CDL tests, air cargo runs and the big rigs for sale are gone. A big rig you already own stays yours.
- Drive: walk out to your vehicle, get in, start the engine, choose where to go (work, home, the gym, the mall, the grocery store, the mechanic, church or the park), press Drive there or Quick drive and the car drives itself, then turn off the engine, get out and walk inside. Walk into work before your shift for a 10 percent in-person bonus. New everyday cars: Family Sedan, Hybrid Hatchback, Family Minivan and Midsize SUV.
- Mechanic: oil, tires, brakes, battery, air filter, washing and body work for every vehicle you own. Pay the shop, or do it yourself with a Mechanic Tool Set, pressing a key for each step.
- Gym: Iron Valley Gym with a day pass or a month. Treadmill, exercise bike, rowing machine, dumbbells and bench, punching bag, and stretching. Press Space to keep going.
- Kitchen: cook breakfast, lunch, dinner and snacks yourself, a key for each step, and plan today's menu. Hunger goes down over time.
- Home Office: set up a desk and computer at home, work from home if your job allows it, and apply for jobs online with a video interview.
- IT jobs: IT Help Desk Technician, Desktop Support Specialist and Computer Repair Technician, plus Network Administrator, Systems Administrator and Cybersecurity Analyst with the new Information Technology degree.
- Game clock: real time or a time you choose. F2 says the time.
- Shops: the YEAH! Store, Kitchen Corner and PC Planet at the mall, Auto Parts and Fresh Market Grocery on Main Street, and every shop has at least 10 products, with real store sounds.
- Friends: a sound and a notification when a player comes online, and search reads out the names it finds. Ctrl+F jumps to the search.
- Sighted players: a top bar with the time, money, place, hunger and energy, and captions of recent messages (Settings).
- 38 new sounds, all real recordings from BigSoundBank (CC0), saved as 44.1 kHz uncompressed WAV: impact wrench, ratchets, air compressor, frying, chopping, mixer, gas stove, kettle, keyboard typing, mouse clicks, printer, car doors, engine turning off, a supermarket and a shopping arcade.

## New in 2.15.0: clear sound

Every one of the 259 sounds is now full quality: 44.1 kHz, 16-bit, uncompressed WAV, made from the original recordings with nothing filtered out. Engines, the plane, thunder, rain and fights use real recordings. The live engine mixer uses numpy so it stays fast. Sources are in `sounds/SOURCES.md`.

## New in 2.14.0: Library, Marina, Arcade and written license tests

- **Library** (Alt+4): free audiobooks from LibriVox: a bookshelf of 33 classics, or search any title or author. Bookmarks for every player, and books keep playing while you play.
- **Marina and Yacht Club** (Alt+5): 14 boats and ships from kayaks to a superyacht; take them out for work or fun. Boating and Ship Captain's License written tests.
- **Arcade** (Alt+6): four games played by sound (Sound Whack, Tone Memory, Stop the Climb, Skee-Ball), tickets and a prize counter.
- **Licenses**: since 2.24.0 everyone has a Driver's License and a CDL. The boating and captain written tests are at the Marina, 6 questions, 4 right to pass.
- **Mall**: a liquor store and a day spa; every store is fully stocked.
- New real recordings at 44.1 kHz (sources in `sounds/SOURCES.md`).

## New in 2.13.0: Livestock Market

- On the Store tab (Alt+E), the Willow Farm Livestock Market sells ten kinds of farm animals. If you have no farm yet, your first animal can come with a ready Starter Farm at Willow Farm for $2,500.
- Every farm animal has its own clear, full-quality recording (44.1 kHz). Hear each one before you buy.
- Long pages now scroll to follow the keyboard focus, and a test checks that every control on every tab has a name for screen readers.

## New in 2.12.0: City Life

- **Mall** (Alt+A): 20 stores, including furniture, clothing, sports, technology, jewelry, books, lingerie and sleepwear, bath and body, toys and baby clothes. **Store** (Alt+E): eight Main Street shops.
- **Bank** (Alt+B): deposit, withdraw and move to or from savings any amount. Get a **bank card with a fingerprint PIN** and pay with it anywhere (three wrong fingers lock it).
- **Jobs** (Alt+J): jobs at schools, the hospital, doctor's and dentist's offices, stores, restaurants, bars and clubs, the airport, train and bus, movies and concerts, and the bank. Every job has a **4-question multiple-choice interview**; 3 right answers and you are hired.
- **Classes** (Alt+R): seven new majors (Medicine, Dental Hygiene, Hospitality, Fashion and Retail, Aviation, Film and Media, Sports Science). Every degree has at least two jobs.
- **Restaurants, Bars and Clubs** (Alt+1): 11 restaurants and 5 bars and clubs, each with its own menu.
- **Airport, Train and Bus** (Alt+2), and **Music and Movies** (Alt+3): concerts and a movie theater.
- **Map** (Alt+M): places to live, work, shop, eat and have fun; rent an apartment in any town.
- **Daily Journal** (Alt+Q): 8 multiple-choice questions about your day.
- **Texting** other players on your phone.
- New real recordings at full quality (44.1 kHz), and background sounds now play at 44.1 kHz. Sources are in `sounds/SOURCES.md`.

## New in 2.11.0: Life Update

- **More college majors** on the Classes tab (Alt+R): Agriculture, Culinary Arts, Music, Veterinary Technology, Psychology and Civil Engineering, each with three courses of lessons and exams. Eleven majors in all.
- **A job for every degree** on the Jobs tab (Alt+J). Each new major unlocks two careers: Farm Manager and Agricultural Extension Agent, Restaurant Chef and Pastry Chef, Music Teacher and Recording Studio Engineer, Veterinary Technician and Animal Shelter Manager, School Counselor and Mental Health Counselor, Civil Engineer and Traffic Safety Engineer.
- **Starter jobs besides trucking**, with no degree needed: Grocery Cashier, Coffee Shop Barista, Farm Hand, Hospital Patient Transporter, School Cafeteria Cook, Animal Shelter Assistant, Library Assistant and Lifeguard.
- **Daily Journal and Life** (Alt+Q): your day is written down for you with the time, along with money earned and spent today. Write your own notes and read earlier days.
- **LifePulse Atlas, merged in**: energy, health, mental health, credit score, monthly bills, a joint household account when married, caring for children as they grow, a quote of the day, and the end-of-day check-in (mood, goodnight text, tomorrow's focus). LifePulse's age and city choices are not included.
- **Town Plaza** (Alt+Z): Maple Ridge General Hospital (checkups, emergency room, flu shots, dentist, eye exams, a counselor and children's checkups), four schools for your children by age, and an adult education center.
- **Friends** (Alt+F): a search box to find a player by name or city, and a list of players online now.
- **Farm Animal Market** (Build tab, Alt+W): chickens, ducks, angora rabbits, goats, sheep, pigs, honeybee hives, dairy cows, alpacas and horses for your finished farm.

The new content and rules are in `life_world.py`. Tests: `tests/test_life_world.py`, and `tests/gui_life_check.sh` opens the real window on a hidden screen (private home folder, no accessibility bus, silent).

## New in 2.10.0: College Degree Careers

- **Degree jobs on the Jobs tab** (Alt+J): earning a college degree on the Classes tab (Alt+R) unlocks two specialized, higher-paying career jobs for that major with degree-specific shift work and sound effects, alongside the 20 percent shift pay bonus per degree:
  - **Education**: Elementary School Teacher ($620/shift) and Special Education Teacher ($720/shift).
  - **Business**: Staff Accountant ($680/shift) and Marketing Manager ($780/shift).
  - **Nursing**: Registered Nurse ($760/shift) and Emergency Room Nurse ($880/shift).
  - **Computer Science**: Software Developer ($820/shift) and Accessibility Engineer ($900/shift).
  - **Criminal Justice**: Police Detective ($740/shift) and Courtroom Legal Specialist ($800/shift).

## New in 2.9.0: Classes

- **Classes tab** (Alt+R on Linux, the Classes button on Android and Windows), with an archery range and a college.
- **Archery classes**: five classes with a coach, from Safety and Stance at 10 meters to Master Archer at 70 meters, plus $15 practice ends. Each end is 6 arrows. The coach tells you the wind before every arrow; shoot aiming left, at the center, or aiming right. You hear the bow, the arrow fly left or right, and it strike the target, and your score is spoken, 10 for a bullseye down to 0 for a miss. Pass a class to unlock the next.
- **College classes**: five majors (Business, Nursing, Computer Science, Education, Criminal Justice), each with 3 courses. Pay $1,500 tuition per course, attend 3 lectures with the class bell and real note-taking sounds, review your notes, then take a 3-question final exam (2 right to pass, A or B grade, 4 credits). Pass all 3 courses to graduate. Every degree makes each job shift pay 20 percent more.
- Fully accessible on Linux, Android and Windows: every class, answer and button is a labeled list row or button, results are spoken and shown in the status line, and nothing needs sight or a mouse.
- 8 new real recorded sounds: a classroom, an old school bell, pen writing, a textbook, the archer's sleeve and arrows striking the target.

## New in 2.8.0

- **Notifications tab** (Alt+N): friend requests, new players, daily streak rewards, pregnancy updates, building progress and pet alerts.
- **Friends tab**: a Send friend request button, Accept and Decline buttons, and a list of everyone who has joined Open World.
- **Daily Streak tab** (Alt+K): every day you join on your account you get $40,000.
- **Pregnancy tab** (Alt+Y): married couples choose the traditional 9 months (40 weeks) or quick 9 days (each day is one month, so each trimester is 3 days). Tracker with weeks, months, trimester, baby size, symptoms, daily cravings, 15 doctor appointments (hear the heartbeat, find out boy or girl), kick counting, baby name talks with your spouse, nursery shopping, and the birth.
- **Build Your Own Home or Farm tab** (Alt+W): buy a lot, build in six stages, move in. Farms grow crops and keep chickens, goats and cows.
- **Pets, Shelter & Vet tab** (Alt+V): adopt from the animal shelter, pet store, groomer and vet. Every time you care for your pet you earn $800.
- **Everyday life**: a Daily Routine row on the Home tab (wake up to an alarm clock, use the bathroom, shower, brush your teeth, get dressed, take vitamins, make toast, microwave a meal, wash the dishes, get the mail, take out the trash, go to bed). Keys jingle when you head out and the light switch clicks when you come home.
- **Everyday neighborhood sounds** now and then when you are not driving, matched to the time of day: Sunday and noon church bells, kids at the playground after school and on weekends, neighbors' dogs, highway traffic, car horns in the city, and air conditioners in summer. Turn them off in Settings.
- 52 new real recorded CC0 sounds, including 26 everyday-life recordings, plus: cats, dogs, pet bowls and toys, bath and dryer, hammers, saw, construction site, chickens, cows, goats, the baby's heartbeat and notification chimes.

## Keys while driving

Your vehicle drives itself (since 2.23.0), so these keys are for listening and doing things on the way.

| Key | Action |
|-----|--------|
| H | horn (slow cars may move over) |
| O | get in or out of the cab when stopped (Arrow keys outside walk around the truck) |
| G / T | outside: break into parked vehicle / hotwire and steal it |
| K / B / C | smoke / drink / check wanted level and handcuffs |
| 1–7 | speed, fuel, distance, traffic around you, time left, next sign, damage and money |
| 8 | list all keys |
| F | where you are going |
| M / E / V | sound effects, engine sound, spoken game messages on or off |
| F7 / F3 / F4 | self-voicing on or off, read the screen, repeat the last message |
| Control | stop the voice |
| S | save |
| P or Esc | pause |
| F1 | help, F6 focus the road |
| Alt+D/J/G/P/L/O/E/A/C/F/N/K/Y/W/V/I/U/B/M/S/T/H | Drive, Jobs, Garage, Plane, School, Home, Store, Mall, Combat, Friends, Notifications, Daily Streak, Pregnancy, Build, Pets, Jail, Courthouse, Bank & Phone, Map, Stats, Settings, Help |

## Build and run on NixOS

```sh
nix-build              # builds ./result/bin/open-world
./result/bin/open-world
```

Or for development: `nix-shell --run "python3 open_world.py"`.

Your saved game is in `~/.local/share/open-world/save.json`.

## Android and Windows

The Android and Windows versions are in [open-world-android](https://github.com/sona-groop/open-world-android). Windows uses the same game as the phone, in a window that works with NVDA, JAWS and Narrator.

## License

Copyright (C) 2026 Carol Weeks and Joshua Hildebrand.
This program is free software: you can redistribute it and/or modify it under the terms of the
GNU Affero General Public License version 3 or later. See [LICENSE](LICENSE).

## Voices

The desktop app can speak with any English voice in Speech Dispatcher (such as OpenEVV and RHVoice) or
with classic eSpeak. Choose one in the "Voice for all my apps" list. Your choice works in all the apps.
