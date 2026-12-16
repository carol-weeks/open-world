# Open World - Copyright Carol Weeks and Joshua Hildebrand - AGPL-3.0-or-later
"""2.20.0: 160 more mall stores (40 departments, 4 stores each) with 40 products in every store,
8 more Main Street shops, the Bright Path store for blind and low vision shoppers (160 products),
the Velvet Rose adults-only boutique (40 products), and colors to choose when you buy.

All store and product names are made up for Open World. No GTK here.
"""

import mall_catalog

COLORS = {
    "clothes": ["Black", "White", "Navy Blue", "Royal Blue", "Sky Blue", "Red", "Pink", "Hot Pink", "Purple",
                "Lavender", "Green", "Mint Green", "Olive", "Yellow", "Orange", "Brown", "Tan", "Gray", "Burgundy",
                "Teal", "Coral", "Cream", "Gold", "Silver"],
    "shoes": ["Black", "White", "Brown", "Tan", "Navy", "Gray", "Red", "Pink", "Purple", "Blue", "Green", "Gold",
              "Silver", "Rainbow"],
    "home": ["White", "Black", "Gray", "Beige", "Navy", "Sage Green", "Blush Pink", "Sky Blue", "Red", "Yellow",
             "Teal", "Lavender"],
    "wood": ["Natural Oak", "Walnut", "Cherry", "Espresso", "White", "Black", "Gray", "Maple"],
    "tech": ["Black", "White", "Silver", "Space Gray", "Rose Gold", "Midnight Blue", "Red", "Green", "Purple"],
    "toys": ["Red", "Blue", "Yellow", "Green", "Pink", "Purple", "Orange", "Rainbow"],
    "metal": ["Gold", "Silver", "Rose Gold", "Platinum", "Black"],
    "vehicle": ["Black", "White", "Silver", "Gray", "Red", "Candy Apple Red", "Blue", "Navy Blue", "Sky Blue",
                "Green", "Forest Green", "Yellow", "Orange", "Purple", "Pink", "Brown", "Gold", "Champagne",
                "Pearl White", "Matte Black"],
}

TIERS = [("budget", 0.7, "A budget-friendly pick"), ("everyday", 1.0, "Good everyday quality"),
         ("premium", 1.45, "Premium quality"), ("designer", 2.2, "Designer quality")]

# (id, department, colors, where it goes at home, base price, sound, "4 store names", "40 products")
DEPARTMENTS = [
    ("womens", "Women's clothing", "clothes", "closet", 40, "hangers",
     "Bella Rose Boutique|Main Street Mercantile Women|Sunvale Style Studio|Maison Lumiere Couture",
     "Blouse;Cardigan;Wrap Dress;Maxi Dress;Little Black Dress;Pencil Skirt;Pleated Skirt;Denim Skirt;Skinny Jeans;"
     "Bootcut Jeans;Wide-Leg Trousers;Capri Pants;Leggings;Tunic Top;Tank Top;Graphic T-Shirt;Turtleneck;Sweater Vest;"
     "Blazer;Pantsuit;Jumpsuit;Romper;Peasant Top;Button-Down Shirt;Off-Shoulder Top;Lace Top;Sundress;Shirt Dress;"
     "Sweater Dress;Cocktail Dress;Evening Gown;Maternity Dress;Maternity Jeans;Cashmere Sweater;Hoodie;Joggers;"
     "Yoga Pants;Denim Jacket;Shawl;Poncho"),
    ("mens", "Men's clothing", "clothes", "closet", 45, "hangers",
     "Gentry and Sons|Main Street Mercantile Men|Ironport Outfitters|Savile Crest Tailors",
     "Dress Shirt;Polo Shirt;Henley Shirt;Flannel Shirt;Oxford Shirt;Crew Neck T-Shirt;V-Neck T-Shirt;Graphic Tee;"
     "Chinos;Khaki Pants;Dress Pants;Straight Jeans;Relaxed Jeans;Cargo Pants;Cargo Shorts;Board Shorts;Sweatpants;"
     "Hoodie;Quarter-Zip Pullover;Crewneck Sweater;Cardigan;Sport Coat;Two-Piece Suit;Three-Piece Suit;Tuxedo;Vest;"
     "Necktie;Bow Tie;Suspenders;Leather Belt;Work Shirt;Overalls;Denim Jacket;Bomber Jacket;Track Suit;"
     "Thermal Shirt;Rugby Shirt;Hawaiian Shirt;Linen Shirt;Turtleneck"),
    ("kidswear", "Kids' clothing", "clothes", "kids", 22, "hangers",
     "Little Sprouts|Kidville Closet|Playful Pockets|Tiny Threads Couture",
     "Dinosaur T-Shirt;Unicorn T-Shirt;Superhero Pajamas;Princess Dress;Tutu Skirt;Overalls;Jeans;Leggings;Sweatpants;"
     "Hoodie;Rain Jacket;Puffer Coat;Snow Pants;Swimsuit;Rash Guard;School Polo;Plaid Jumper;Khaki Shorts;Sundress;"
     "Party Dress;Clip-On Tie Set;Button-Down Shirt;Fleece Jacket;Cardigan;Christmas Sweater;Halloween Costume;"
     "Soccer Jersey;Baseball Tee;Ballet Leotard;Karate Uniform;Mittens and Hat Set;Knee-High Socks;Pajama Set;"
     "Romper;Bike Shorts;Tank Top;Cargo Pants;Bathrobe;Dress-Up Cape;Graphic Sweatshirt"),
    ("babywear", "Baby clothing and gear", "clothes", "kids", 18, "hangers",
     "Cuddle Bug Baby|Lullaby Lane|Snuggle Nest|Bonbon Bebe",
     "Onesie Five Pack;Footed Sleeper;Sleep Sack;Swaddle Blanket;Bib Set;Burp Cloths;Baby Socks;Mittens;Knit Hat;"
     "Baby Booties;Sun Hat;Snowsuit;Baby Jeans;Tutu Romper;Bow Headband;Teething Ring;Pacifier Two Pack;Baby Bottles;"
     "Bottle Brush;Sippy Cup;Baby Spoons;Diaper Bag;Changing Pad;Diapers, Big Box;Baby Wipes;Diaper Cream;"
     "Baby Shampoo;Hooded Towel;Baby Bathtub;Baby Carrier;Stroller;Car Seat;High Chair;Bouncer Seat;Play Mat;"
     "Activity Gym;Soft Rattle;Crinkle Book;Baby Monitor;Night Light"),
    ("shoes", "Shoes", "shoes", "shoes", 55, "footstep",
     "Step Right Shoes|Sole Mates|Footloose Footwear|Heel and Toe Atelier",
     "Running Shoes;Walking Shoes;Cross Trainers;Basketball Sneakers;Canvas Sneakers;Slip-On Sneakers;High-Top Sneakers;"
     "Loafers;Oxfords;Wingtips;Boat Shoes;Ballet Flats;Mary Janes;Pumps;Stiletto Heels;Wedge Sandals;Platform Shoes;"
     "Kitten Heels;Ankle Boots;Knee-High Boots;Cowboy Boots;Work Boots;Steel-Toe Boots;Hiking Boots;Rain Boots;"
     "Snow Boots;Chelsea Boots;Combat Boots;Flip-Flops;Slides;Strappy Sandals;Gladiator Sandals;Clogs;Moccasins;"
     "Slippers;Water Shoes;Golf Shoes;Cleats;Dance Shoes;Light-Up Kids' Sneakers"),
    ("athletic", "Athletic wear", "clothes", "closet", 35, "whoosh_2",
     "Peak Performance|Sweat Shop Gym Gear|Endurance Athletics|Olympus Pro Sport",
     "Sports Bra;Running Shorts;Compression Leggings;Training Tank;Moisture-Wicking Tee;Track Jacket;Track Pants;"
     "Windbreaker;Cycling Shorts;Cycling Jersey;Yoga Top;Yoga Shorts;Tennis Skirt;Tennis Polo;Golf Polo;Golf Pants;"
     "Swim Trunks;One-Piece Swimsuit;Bikini;Wetsuit;Rash Guard;Basketball Shorts;Basketball Jersey;Football Practice Jersey;"
     "Soccer Shorts;Baseball Pants;Sweatband Set;Athletic Socks Six Pack;Running Hat;Gym Gloves;Thermal Base Layer;"
     "Ski Pants;Ski Jacket;Hiking Pants;Rain Shell;Fleece Pullover;Zip Hoodie;Joggers;Dance Leotard;Martial Arts Gi"),
    ("outerwear", "Coats and rain gear", "clothes", "closet", 70, "hangers",
     "Weatherproof Outfitters|Storm and Snow|North Ridge Coats|Arctic Luxe",
     "Raincoat;Rain Poncho;Trench Coat;Pea Coat;Wool Overcoat;Puffer Jacket;Down Parka;Ski Jacket;Fleece Jacket;"
     "Windbreaker;Denim Jacket;Leather Jacket;Suede Jacket;Bomber Jacket;Varsity Jacket;Barn Coat;Quilted Vest;"
     "Fleece Vest;Shacket;Cape Coat;Faux Fur Coat;Duffle Coat;Anorak;Softshell Jacket;Hunting Jacket;Motorcycle Jacket;"
     "Rain Pants;Snow Pants;Snow Bibs;Waterproof Gloves;Wool Mittens;Knit Beanie;Ear Muffs;Scarf;Rain Hat;"
     "Golf Umbrella;Compact Umbrella;Clear Bubble Umbrella;Hand Warmers;Neck Gaiter"),
    ("sleepwear", "Pajamas and loungewear", "clothes", "dresser", 25, "carpet_step",
     "Sweet Dreams PJs|Lazy Sunday Lounge|Cloud Nine Sleepwear|Moonlit Silk",
     "Flannel Pajama Set;Cotton Pajama Set;Fleece Pajamas;Footed Onesie;Nightshirt;Nightgown;Sleep Shorts Set;"
     "Matching Family Pajamas;Holiday Pajamas;Plush Robe;Waffle Robe;Hooded Robe;Lounge Pants;Lounge Hoodie;"
     "Sweatshirt Set;Thermal Long Johns;Sleep Mask;Fuzzy Socks;Slipper Socks;House Slippers;Moccasin Slippers;"
     "Silk Pillowcase;Bed Jacket;Lounge Dress;Jogger Set;Cozy Cardigan;Knit Lounge Set;Bamboo Pajamas;"
     "Cooling Pajamas;Kaftan;Satin Sleep Set;Snuggle Blanket Hoodie;Wearable Blanket;Nursing Pajamas;Maternity Robe;"
     "Boxer Shorts Three Pack;Undershirt Three Pack;Cotton Socks Ten Pack;Tank Top Sleep Set;Spa Headband"),
    ("accessories", "Handbags and accessories", "clothes", "closet", 30, "shopping_bag",
     "Carry All Bags|Belt and Buckle|Tote-ally Yours|Atelier Noir Leather",
     "Tote Bag;Crossbody Bag;Shoulder Bag;Clutch;Backpack Purse;Wristlet;Wallet;Card Holder;Coin Purse;Belt Bag;"
     "Messenger Bag;Laptop Bag;Briefcase;Duffel Bag;Weekender Bag;Diaper Backpack;Beach Bag;Straw Hat;Baseball Cap;"
     "Fedora;Sun Visor;Bucket Hat;Beret;Leather Belt;Woven Belt;Silk Scarf;Infinity Scarf;Leather Gloves;Hair Clips Set;"
     "Scrunchies Set;Headband;Bandana;Keychain;Luggage Tag;Passport Holder;Umbrella;Phone Lanyard;Pocket Square;"
     "Cufflinks;Tie Clip"),
    ("jewelry", "Jewelry and watches", "metal", "jewelry", 80, "chime",
     "Sparkle and Shine|Golden Hour Jewelers|Heirloom Gems|Diamond District Fine Jewelry",
     "Stud Earrings;Hoop Earrings;Drop Earrings;Pearl Necklace;Pendant Necklace;Locket;Chain Necklace;Choker;"
     "Tennis Bracelet;Charm Bracelet;Bangle Set;Cuff Bracelet;Anklet;Promise Ring;Engagement Ring;Wedding Band;"
     "Birthstone Ring;Class Ring;Signet Ring;Stackable Rings;Brooch;Hair Pin;Body Chain;Toe Ring;Nose Stud;"
     "Men's Chain;Men's Bracelet;Dog Tag Necklace;Talking Watch;Braille Watch;Smart Watch Band;Dress Watch;"
     "Sport Watch;Pocket Watch;Jewelry Cleaner;Ring Sizer;Name Necklace;Cross Necklace;Friendship Bracelets;"
     "Jewelry Travel Case"),
    ("beauty", "Beauty and makeup", "home", "bathroom", 18, "cupboard",
     "Glow Up Beauty|Blush and Brush|Radiance Cosmetics|Velvet Luxe Beauty",
     "Foundation;Concealer;Face Powder;Blush;Bronzer;Highlighter;Eyeshadow Palette;Eyeliner;Mascara;Brow Pencil;"
     "Lipstick;Lip Gloss;Lip Liner;Lip Balm;Setting Spray;Primer;Makeup Brush Set;Beauty Sponge;Makeup Remover;"
     "Cleansing Wipes;Face Wash;Toner;Moisturizer;Night Cream;Eye Cream;Serum;Sunscreen;Face Mask Set;Sheet Masks;"
     "Nail Polish;Nail Polish Remover;Manicure Kit;False Lashes;Lash Curler;Tweezers;Compact Mirror;Makeup Bag;"
     "Lighted Vanity Mirror;Braille-Labeled Makeup Kit;Gift Set"),
    ("hair", "Hair care and salon", "home", "bathroom", 16, "cupboard",
     "Curl Up and Dye|Mane Street Salon Supply|Silk Strands|Salon Prestige",
     "Shampoo;Conditioner;Leave-In Conditioner;Dry Shampoo;Hair Mask;Hair Oil;Curl Cream;Styling Gel;Hair Spray;Mousse;"
     "Heat Protectant;Detangling Spray;Wide-Tooth Comb;Paddle Brush;Round Brush;Hair Dryer;Flat Iron;Curling Iron;"
     "Hot Rollers;Hair Straightening Brush;Electric Clippers;Beard Trimmer;Beard Oil;Shaving Kit;Hair Ties;Bobby Pins;"
     "Claw Clips;Satin Bonnet;Silk Scrunchies;Shower Cap;Hair Color Kit;Wig;Wig Stand;Hair Extensions;Braiding Hair;"
     "Edge Control;Scalp Massager;Kids' Detangler;Travel Hair Kit;Salon Cape"),
    ("bath", "Bath and body", "home", "bathroom", 12, "splash",
     "Bubble and Bloom|Suds and Scents|Lavender Fields Bath|Spa Royale",
     "Body Wash;Bar Soap Set;Hand Soap;Bubble Bath;Bath Bombs;Bath Salts;Shower Steamers;Body Lotion;Body Butter;"
     "Hand Cream;Foot Cream;Body Scrub;Body Oil;Body Mist;Deodorant;Loofah;Bath Brush;Pumice Stone;Shower Cap;"
     "Bath Pillow;Bath Tray;Scented Candle;Wax Melts;Room Spray;Reed Diffuser;Essential Oil Set;Diffuser;"
     "Plush Bath Towels;Bath Mat;Shower Curtain;Toothbrush Set;Electric Toothbrush;Toothpaste;Mouthwash;Floss;"
     "Cotton Swabs;Cotton Pads;Razor Set;Spa Gift Basket;Travel Toiletry Kit"),
    ("fragrance", "Perfume and cologne", "home", "dresser", 45, "chime",
     "Scent Sational|Aroma Avenue|Essence and Oud|Parfumerie Royale",
     "Floral Perfume;Fruity Perfume;Vanilla Perfume;Citrus Perfume;Rose Perfume;Lavender Perfume;Jasmine Perfume;"
     "Musk Perfume;Ocean Breeze Perfume;Sweet Pea Body Spray;Fresh Cologne;Woodsy Cologne;Spicy Cologne;"
     "Leather Cologne;Sport Cologne;Aftershave;Aftershave Balm;Solid Perfume;Roll-On Perfume Oil;Travel Spray;"
     "Perfume Sampler Set;Cologne Sampler Set;Gift Set with Lotion;Hair Perfume;Linen Spray;Pillow Mist;Kids' Body Spray;"
     "Unisex Fragrance;Amber Perfume;Coconut Body Mist;Peony Perfume;Cedar Cologne;Bergamot Cologne;"
     "Gardenia Perfume;Honeysuckle Perfume;Peppermint Cologne;Sandalwood Oil;Perfume Atomizer;Vintage Perfume Bottle;"
     "Signature Scent Bar Session"),
    ("furniture", "Furniture", "wood", "living", 400, "couch_sit",
     "Cozy Corner Furniture|Hearthstone Home|Oak and Iron Furnishings|Grand Manor Interiors",
     "Sofa;Loveseat;Sectional Couch;Recliner;Rocking Chair;Accent Chair;Ottoman;Coffee Table;End Table;Console Table;"
     "TV Stand;Bookcase;Dining Table;Dining Chairs Set of Four;Bar Stools;Kitchen Island Cart;China Cabinet;"
     "Queen Bed Frame;King Bed Frame;Twin Bed;Bunk Beds;Daybed;Futon;Mattress;Nightstand;Dresser;Chest of Drawers;"
     "Wardrobe;Vanity Table;Desk;Office Chair;Filing Cabinet;Shoe Cabinet;Coat Rack;Entryway Bench;Toy Storage Cubes;"
     "Kids' Table and Chairs;Patio Table Set;Porch Swing;Hammock"),
    ("bedding", "Bedding and linens", "home", "hall", 35, "carpet_step",
     "Snooze Bedding|Linen Closet Co.|Featherbed Lane|Egyptian Thread House",
     "Sheet Set;Flannel Sheets;Fitted Sheet;Pillowcases;Comforter;Duvet Cover;Quilt;Bedspread;Weighted Blanket;"
     "Throw Blanket;Electric Blanket;Mattress Pad;Mattress Protector;Memory Foam Topper;Bed Pillows;Body Pillow;"
     "Cooling Pillow;Decorative Pillows;Bed Skirt;Kids' Comforter;Crib Sheets;Bath Towels;Hand Towels;Washcloths;"
     "Beach Towels;Kitchen Towels;Tablecloth;Placemats;Cloth Napkins;Curtains;Blackout Curtains;Curtain Rod;"
     "Area Rug;Runner Rug;Doormat;Bath Rug;Shower Curtain;Laundry Hamper;Garment Bags;Under-Bed Storage"),
    ("kitchen", "Kitchen and cookware", "home", "kitchen", 25, "dishes",
     "Kitchen Corner Too|The Busy Spoon|Copper Pot Kitchen|Chef's Table Atelier",
     "Nonstick Frying Pan;Cast Iron Skillet;Saucepan;Stock Pot;Dutch Oven;Wok;Roasting Pan;Baking Sheets;Muffin Tin;"
     "Cake Pans;Pie Dish;Mixing Bowls;Measuring Cups;Measuring Spoons;Talking Measuring Cup;Chef's Knife;Knife Block;"
     "Cutting Boards;Spatula Set;Whisk;Ladle;Tongs;Can Opener;Vegetable Peeler;Grater;Colander;Salad Spinner;"
     "Dinnerware Set;Glassware Set;Coffee Mugs;Flatware Set;Food Storage Containers;Lunch Box;Water Bottle;"
     "Tea Kettle;Oven Mitts;Apron;Spice Rack;Dish Rack;Talking Kitchen Timer"),
    ("decor", "Home decor", "home", "living", 30, "chime",
     "Nest and Nook|Cozy Cottage Decor|Artisan Home|Gilded Gallery",
     "Wall Art;Framed Photo Collage;Mirror;Wall Clock;Talking Wall Clock;Table Lamp;Floor Lamp;String Lights;"
     "Candle Holders;Vase;Artificial Flowers;Potted Plant;Succulent Set;Throw Pillows;Picture Frames;Bookends;"
     "Decorative Bowl;Tray;Wind Chimes;Wreath;Seasonal Garland;Doormat;Welcome Sign;Wall Shelves;Floating Shelves;"
     "Baskets;Storage Boxes;Wall Decals;Tapestry;Clock Radio;Snow Globe;Figurines;Fountain;Aquarium Kit;"
     "Salt Lamp;Lava Lamp;Globe;Sculpture;Faux Fireplace;Birdcage Decor"),
    ("lighting", "Lighting", "home", "living", 30, "light_switch",
     "Bright Ideas Lighting|Lamp Post|Lumen Lane|Chandelier House",
     "Ceiling Fan with Light;Chandelier;Pendant Light;Flush Mount Light;Track Lighting;Floor Lamp;Arc Floor Lamp;"
     "Table Lamp;Desk Lamp;Reading Lamp;Bedside Touch Lamp;Night Light;Kids' Star Projector;Smart Bulbs;LED Bulbs Pack;"
     "Dimmer Switch;Motion Sensor Light;Under-Cabinet Lights;LED Strip Lights;String Lights;Fairy Lights;Lantern;"
     "Flashlight;Headlamp;Solar Garden Lights;Porch Light;Security Floodlight;Landscape Lights;Lamp Shade;"
     "Vanity Light Bar;Wall Sconce;Picture Light;Neon Sign;Salt Lamp;Sunrise Alarm Light;Light Therapy Lamp;"
     "Magnifier Lamp;Battery Candles;Emergency Lantern;Talking Light Detector"),
    ("appliances", "Appliances", "home", "laundry", 150, "microwave",
     "Appliance Depot|Home Helpers|Whirl and Wash|Elite Kitchen Appliances",
     "Refrigerator;Freezer Chest;Range Oven;Wall Oven;Cooktop;Microwave;Dishwasher;Washer;Dryer;Washer and Dryer Set;"
     "Talking Microwave;Air Fryer;Slow Cooker;Pressure Cooker;Toaster;Toaster Oven;Blender;Food Processor;Stand Mixer;"
     "Hand Mixer;Coffee Maker;Espresso Machine;Electric Kettle;Rice Cooker;Waffle Maker;Bread Machine;Ice Maker;"
     "Water Filter Pitcher;Juicer;Vacuum Cleaner;Robot Vacuum;Steam Mop;Carpet Cleaner;Iron;Garment Steamer;"
     "Space Heater;Air Purifier;Humidifier;Dehumidifier;Window Air Conditioner"),
    ("electronics", "Electronics and computers", "tech", "desk", 120, "computer_on",
     "Circuit City Plaza|Byte Shop|PC Pro Center|Quantum Electronics",
     "Laptop;Desktop Computer;All-in-One Computer;Gaming Laptop;Chromebook;Monitor;Keyboard;Talking Keyboard;"
     "Mouse;Printer;Braille Embosser;Scanner;External Hard Drive;USB Flash Drive;Router;Mesh Wi-Fi;Webcam;Microphone;"
     "Headset;Computer Speakers;Smart TV;Soundbar;Streaming Stick;Blu-ray Player;Home Theater System;Projector;"
     "Smart Speaker;Smart Display;Smart Plug Set;Smart Thermostat;Video Doorbell;Security Camera;Surge Protector;"
     "Laptop Stand;Desk Fan;Battery Pack;Power Bank;Cables Kit;Screen Cleaner;Tech Backpack"),
    ("phones", "Phones and tablets", "tech", "desk", 60, "phone_text",
     "Talk More Mobile|Connect Wireless|Signal Strong|Elite Mobile Lounge",
     "Smartphone;Flip Phone;Big-Button Phone;Kids' Smartwatch;Tablet;Kids' Tablet;E-Reader;Phone Case;Rugged Phone Case;"
     "Wallet Phone Case;Screen Protector;Wireless Charger;Fast Charger;Car Charger;Charging Cable;Charging Station;"
     "Wireless Earbuds;Bluetooth Headphones;Bone Conduction Headphones;Bluetooth Speaker;Car Phone Mount;Selfie Stick;"
     "Tripod;Phone Lanyard;Pop Grip;Stylus Pen;Tablet Keyboard;Tablet Stand;Phone Wallet Sticker;Power Bank;"
     "Memory Card;Phone Cleaning Kit;Waterproof Phone Pouch;Phone Plan Starter Kit;Hearing Aid Streamer;"
     "Smartwatch;Fitness Tracker;Item Tracker Tags;Braille Phone Cover;Voice Recorder"),
    ("audio", "Audio and music gear", "tech", "music", 60, "chime",
     "Sound Wave Audio|Groove Gear|Studio Row|Concert Grand Audio",
     "Acoustic Guitar;Electric Guitar;Bass Guitar;Ukulele;Banjo;Mandolin;Violin;Cello;Keyboard Piano;Digital Piano;"
     "Electronic Drum Kit;Drum Sticks;Cajon;Bongos;Tambourine;Harmonica;Flute;Clarinet;Saxophone;Trumpet;"
     "Guitar Amplifier;Guitar Strings;Guitar Picks;Capo;Clip-On Tuner;Metronome;Music Stand;Microphone;Mic Stand;"
     "Audio Interface;Studio Headphones;Studio Monitors;Turntable;Vinyl Records;CD Player;Karaoke Machine;"
     "Bluetooth Speaker;Instrument Cable;Gig Bag;Braille Music Book"),
    ("videogames", "Video games", "tech", "bookshelf", 40, "arcade_start",
     "Game Zone|Level Up Games|Pixel Palace|Grand Arcade Gaming",
     "Game Console;Handheld Console;Wireless Controller;Adaptive Controller;Gaming Headset;Charging Dock;"
     "Audio Adventure Game;Racing Game;Sports Game;Football Game;Basketball Game;Soccer Game;Fighting Game;"
     "Puzzle Game;Party Game;Dance Game;Music Rhythm Game;Farming Game;Life Sim Game;Cooking Game;Trivia Game;"
     "Card Game Collection;Mystery Game;Fantasy Adventure Game;Space Adventure Game;Kart Racing Game;Platform Game;"
     "Fitness Game;Golf Game;Fishing Game;Board Game Collection;Accessible Audio Game Pack;Game Gift Card;"
     "Memory Card;Gaming Chair;Gaming Desk;Racing Wheel;Flight Stick;Arcade Stick;Retro Console"),
    ("toys", "Toys", "toys", "toybox", 20, "toy_squeak",
     "Toy Box Junction|Fun Factory|Wonder Toys|Imagination Emporium",
     "Teddy Bear;Talking Doll;Baby Doll;Dollhouse;Action Figure;Toy Cars Set;Race Track;Toy Train Set;Building Blocks;"
     "Magnetic Tiles;Puzzle;Shape Sorter;Stacking Rings;Musical Keyboard Toy;Toy Drum;Xylophone;Play Kitchen;"
     "Play Food Set;Toy Tool Bench;Doctor Kit;Tea Party Set;Dress-Up Trunk;Puppet Theater;Hand Puppets;Plush Unicorn;"
     "Plush Dinosaur;Remote Control Car;Ride-On Car;Tricycle;Scooter;Jump Rope;Hula Hoop;Bubble Machine;Kite;"
     "Sand Toys;Water Table;Beeping Ball;Board Game;Card Game;Science Kit"),
    ("books", "Books", "none", "bookshelf", 15, "page_turn",
     "Page Turners|Story Time Books|Chapter and Verse|First Edition Rare Books",
     "Mystery Novel;Romance Novel;Thriller;Science Fiction Novel;Fantasy Novel;Historical Novel;Western Novel;"
     "Classic Literature;Poetry Book;Short Stories;Biography;Memoir;Self-Help Book;Cookbook;Gardening Book;"
     "Travel Guide;History Book;Science Book;Bible;Devotional;Prayer Journal;Children's Picture Book;Board Book;"
     "Chapter Book;Young Adult Novel;Comic Book;Graphic Novel;Large Print Novel;Braille Book;Audiobook;"
     "Dictionary;Atlas;Encyclopedia;Coloring Book;Activity Book;Puzzle Book;Crossword Book;Journal;Planner;"
     "Book Light"),
    ("crafts", "Arts and crafts", "toys", "hall", 10, "page_turn",
     "Craft Corner|Paint and Paper|Yarn Barn|Artisan Atelier Supply",
     "Acrylic Paint Set;Watercolor Set;Oil Paint Set;Paint Brushes;Canvas Panels;Easel;Sketchbook;Colored Pencils;"
     "Markers;Crayons;Chalk;Clay;Pottery Wheel;Polymer Clay;Beads Kit;Jewelry Making Kit;Knitting Needles;Yarn;"
     "Crochet Hooks;Embroidery Kit;Cross-Stitch Kit;Quilting Fabric;Sewing Machine;Thread Set;Scissors;Glue Gun;"
     "Glitter;Stickers;Scrapbook;Stamps and Ink;Origami Paper;Construction Paper;Felt Sheets;Pipe Cleaners;"
     "Pom-Poms;Wood Craft Kit;Candle Making Kit;Soap Making Kit;Tie-Dye Kit;Tactile Craft Kit"),
    ("party", "Party and seasonal", "toys", "hall", 8, "chime",
     "Party Palace|Celebrate Today|Confetti Corner|Gala Event Rentals",
     "Birthday Balloons;Helium Tank;Party Plates;Party Cups;Napkins;Tablecloth;Streamers;Banner;Confetti;Party Hats;"
     "Noisemakers;Pinata;Party Favors;Goody Bags;Birthday Candles;Cake Topper;Gift Wrap;Gift Bags;Greeting Cards;"
     "Bows and Ribbon;Christmas Tree;Christmas Lights;Ornaments;Stockings;Nativity Set;Halloween Costume;Pumpkin Carving Kit;"
     "Easter Basket;Easter Eggs;Valentine Cards;Fourth of July Flag;Sparklers;Thanksgiving Centerpiece;"
     "New Year Party Kit;Baby Shower Kit;Wedding Decor Kit;Graduation Kit;Photo Booth Props;Disco Ball;Bubble Wands"),
    ("sports", "Sporting goods", "toys", "garage", 30, "whoosh",
     "Sport Stop|All Star Sports|Pro Shop Plaza|Champions Elite Sports",
     "Basketball;Basketball Hoop;Football;Soccer Ball;Volleyball;Baseball Glove;Baseball Bat;Softball;Tennis Racket;"
     "Tennis Balls;Pickleball Set;Badminton Set;Golf Clubs;Golf Balls;Bowling Ball;Goalball;Beep Baseball;"
     "Audible Soccer Ball;Hockey Stick;Lacrosse Stick;Skateboard;Roller Skates;Inline Skates;Ice Skates;"
     "Yoga Mat;Dumbbells;Kettlebell;Resistance Bands;Jump Rope;Exercise Ball;Punching Bag;Boxing Gloves;"
     "Treadmill;Exercise Bike;Rowing Machine;Weight Bench;Pull-Up Bar;Trampoline;Archery Set;Fishing Rod"),
    ("outdoor", "Outdoor and camping", "home", "garage", 40, "grass_step",
     "Trailhead Outfitters|Camp Out|Wild Country Gear|Summit Expedition",
     "Tent;Sleeping Bag;Sleeping Pad;Camping Chair;Camping Table;Camp Stove;Lantern;Headlamp;Cooler;Water Jug;"
     "Hiking Backpack;Day Pack;Trekking Poles;Compass;Talking Compass;First Aid Kit;Bug Spray;Sunscreen;"
     "Hammock;Camp Cookware;Marshmallow Sticks;Fire Starter;Portable Grill;Charcoal;Picnic Basket;Picnic Blanket;"
     "Binoculars;Fishing Tackle Box;Kayak;Paddle;Life Jacket;Inflatable Pool;Pool Float;Swim Goggles;Snorkel Set;"
     "Beach Umbrella;Beach Chairs;Wagon Cart;Bird Feeder;Bird House"),
    ("pets", "Pet supplies", "home", "hall", 15, "dog_bark",
     "Paws and Claws|Happy Tails|Furry Friends Market|Pampered Pet Boutique",
     "Dog Food;Cat Food;Puppy Food;Kitten Food;Dog Treats;Cat Treats;Dental Chews;Dog Bed;Cat Bed;Crate;Pet Carrier;"
     "Leash;Collar;Harness;Name Tag;Dog Sweater;Dog Raincoat;Booties;Food Bowl;Water Fountain;Automatic Feeder;"
     "Litter Box;Cat Litter;Scratching Post;Cat Tree;Squeaky Toy;Rope Toy;Tennis Balls;Chew Bones;Catnip Toys;"
     "Laser Pointer;Brush;Nail Clippers;Pet Shampoo;Poop Bags;Fish Tank;Fish Food;Bird Cage;Bird Seed;Hamster Habitat"),
    ("garden", "Garden and plants", "home", "garage", 15, "grass_step",
     "Green Thumb Garden|Bloom and Grow|Sunflower Nursery|Royal Botanical Gardens",
     "Tomato Plants;Pepper Plants;Herb Garden Kit;Strawberry Plants;Blueberry Bush;Apple Tree;Rose Bush;Tulip Bulbs;"
     "Sunflower Seeds;Wildflower Seeds;Vegetable Seeds;Hanging Basket;Potted Fern;Orchid;Cactus;House Plants Set;"
     "Potting Soil;Compost;Mulch;Fertilizer;Flower Pots;Raised Garden Bed;Watering Can;Garden Hose;Sprinkler;"
     "Rain Barrel;Garden Gloves;Trowel;Pruning Shears;Rake;Shovel;Wheelbarrow;Lawn Mower;Leaf Blower;Garden Bench;"
     "Bird Bath;Garden Gnome;Wind Spinner;Stepping Stones;Sensory Garden Kit"),
    ("hardware", "Hardware and tools", "home", "garage", 25, "build_hammer",
     "Nuts and Bolts Hardware|Fix It Shop|Tool Time Pro|Master Builder Supply",
     "Hammer;Screwdriver Set;Cordless Drill;Drill Bits;Socket Set;Wrench Set;Pliers;Tape Measure;Talking Tape Measure;"
     "Level;Stud Finder;Utility Knife;Saw;Circular Saw;Toolbox;Workbench;Ladder;Step Stool;Nails;Screws;"
     "Wall Anchors;Duct Tape;Super Glue;Wood Glue;Sandpaper;Paint;Paint Rollers;Paint Brushes;Drop Cloth;Caulk;"
     "Light Bulbs;Extension Cord;Smoke Alarms;Carbon Monoxide Alarm;Fire Extinguisher;Door Lock;Doorbell;Padlock;"
     "Safety Glasses;Work Gloves"),
    ("autoacc", "Car accessories", "tech", "garage", 20, "keys_jingle",
     "Car Care Corner|Auto Zone Plaza|Road Ready Gear|Luxury Auto Boutique",
     "Seat Covers;Floor Mats;Steering Wheel Cover;Sunshade;Car Phone Mount;Dash Camera;Backup Camera;"
     "Bluetooth Car Kit;Car Charger;Car Vacuum;Car Wash Kit;Wax;Tire Shine;Air Freshener;Trash Can;Trunk Organizer;"
     "Cargo Net;Roof Rack;Bike Rack;Hitch Cover;Jumper Cables;Jump Starter;Tire Inflator;Tire Gauge;Emergency Kit;"
     "Flashlight;Ice Scraper;Snow Brush;Wiper Blades;Motor Oil;Coolant;Windshield Washer Fluid;Car Cover;"
     "Kids' Seat Organizer;Booster Seat;Pet Car Seat;Keychain;Key Finder;License Plate Frame;Car Emblem Decals"),
    ("office", "Office and school supplies", "toys", "desk", 6, "page_turn",
     "Paper Trail|Back to School Supply|Office Hub|Executive Stationery",
     "Notebooks;Binders;Folders;Loose-Leaf Paper;Printer Paper;Pens;Pencils;Mechanical Pencils;Highlighters;"
     "Erasers;Pencil Case;Backpack;Lunch Bag;Calculator;Talking Calculator;Ruler;Protractor;Compass Set;Scissors;"
     "Glue Sticks;Tape Dispenser;Stapler;Staples;Paper Clips;Sticky Notes;Index Cards;Label Maker;Braille Labeler;"
     "Desk Organizer;Planner;Wall Calendar;Whiteboard;Dry-Erase Markers;Corkboard;Push Pins;Shredder;"
     "Laminator;Envelopes;Stamps;Bold-Line Paper"),
    ("candy", "Candy and sweets", "none", "pantry", 4, "drink_open",
     "Sugar Rush|Sweet Tooth Shoppe|Candy Cane Lane|Chocolatier Belle",
     "Milk Chocolate Bar;Dark Chocolate Bar;Chocolate Truffles;Box of Chocolates;Gummy Bears;Gummy Worms;Sour Candy;"
     "Jelly Beans;Licorice;Lollipops;Rock Candy;Cotton Candy;Caramels;Toffee;Fudge;Peanut Brittle;Saltwater Taffy;"
     "Candy Corn;Peppermints;Butterscotch;Mints Tin;Bubble Gum;Hard Candy Mix;Chocolate Covered Pretzels;"
     "Chocolate Covered Strawberries;Candy Apples;Marshmallows;Hot Cocoa Mix;Candy Necklace;Pixie Sticks;"
     "Candy Bars Variety Pack;Sugar-Free Candy;Gourmet Jelly Beans;Malted Milk Balls;Nonpareils;Candy Buttons;"
     "Rainbow Lollipop;Chocolate Bunny;Candy Bouquet;Pick and Mix Bag"),
    ("gourmet", "Gourmet food and snacks", "none", "pantry", 8, "silverware",
     "Snack Shack|Pantry Plus|Gourmet Gallery|Epicure Fine Foods",
     "Potato Chips;Tortilla Chips;Salsa;Popcorn;Pretzels;Trail Mix;Mixed Nuts;Crackers;Cheese Board Kit;Beef Jerky;"
     "Granola Bars;Cereal;Oatmeal;Pancake Mix;Maple Syrup;Honey;Jam;Peanut Butter;Pasta;Pasta Sauce;Olive Oil;"
     "Balsamic Vinegar;Spice Set;Hot Sauce;BBQ Sauce;Coffee Beans;Tea Sampler;Hot Cocoa;Cookies;Brownie Mix;"
     "Cake Mix;Frosting;Sprinkles;Rice;Beans;Soup Cans;Bread;Bagels;Muffins;Gift Basket"),
    ("health", "Health and pharmacy", "none", "medicine", 10, "vitamins",
     "Well Care Pharmacy|Health Hut|Remedy Row|Apothecary Prestige",
     "Multivitamins;Vitamin C;Vitamin D;Fish Oil;Probiotics;Pain Reliever;Cold Medicine;Allergy Medicine;Cough Drops;"
     "Antacid;Sleep Aid;First Aid Kit;Bandages;Antibiotic Ointment;Hydrocortisone Cream;Talking Thermometer;"
     "Talking Blood Pressure Monitor;Pulse Oximeter;Heating Pad;Ice Pack;Knee Brace;Wrist Brace;Compression Socks;"
     "Pill Organizer;Talking Pill Reminder;Hand Sanitizer;Face Masks;Lip Balm;Eye Drops;Contact Lens Solution;"
     "Hearing Aid Batteries;Reading Glasses;Walker;Cane;Shower Chair;Grab Bars;Reacher Grabber;Talking Scale;"
     "Prenatal Vitamins;Baby Medicine"),
    ("eyewear", "Eyewear", "metal", "jewelry", 25, "chime",
     "Clear View Optical|Spectacle Spot|Focus Eyewear|Vision Luxe",
     "Aviator Sunglasses;Wayfarer Sunglasses;Round Sunglasses;Cat-Eye Sunglasses;Sport Sunglasses;Polarized Sunglasses;"
     "Kids' Sunglasses;Clip-On Sunglasses;Wraparound Sunglasses for Light Sensitivity;Reading Glasses;"
     "Blue Light Glasses;Prescription Frames;Rimless Frames;Bifocals;Progressive Lenses;Safety Glasses;Swim Goggles;"
     "Ski Goggles;Glasses Case;Hard Case;Glasses Chain;Lens Cleaner;Microfiber Cloths;Glasses Repair Kit;"
     "Contact Lenses;Contact Lens Case;Eye Mask;Hand Magnifier;Lighted Magnifier;Pocket Magnifier;Monocular;"
     "Low Vision Filter Glasses;Night Driving Glasses;Readers Three Pack;Fashion Frames;Kids' Frames;Sport Frames;"
     "Glasses Strap;Eye Wash;Anti-Fog Spray"),
    ("gifts", "Gifts and collectibles", "home", "hall", 20, "chime",
     "Treasure Trove Gifts|Keepsake Corner|Collector's Cove|Heritage Heirlooms",
     "Gift Card;Personalized Mug;Photo Blanket;Engraved Keychain;Memory Box;Music Box;Snow Globe;Figurine;"
     "Collectible Coins;Stamp Album;Trading Cards;Model Car;Model Train;Model Ship;Puzzle Box;Fortune Cookies;"
     "Gourmet Gift Basket;Fruit Basket;Flowers Bouquet;Potted Orchid;Candle Gift Set;Spa Gift Set;Wine Glasses Set;"
     "Picture Frame;Family Tree Print;Star Map Print;Engraved Watch;Birthstone Charm;Plush Animal;Balloon Bouquet;"
     "Teddy Bear in a Box;Cookie Tin;Chocolate Box;Tea Gift Set;Coffee Gift Set;Personalized Ornament;"
     "Desk Name Plate;Bookmark Set;Tactile Map of Open World;Thank You Card Set"),
]

# Main Street (Store tab): 8 more shops, one each, 40 products.
MAIN_STREET = [
    ("bakery", "Sunrise Bakery", "none", "pantry", 3, "cook_bread",
     "White Bread;Whole Wheat Bread;Sourdough Loaf;Rye Bread;French Baguette;Dinner Rolls;Croissants;Bagels;"
     "English Muffins;Blueberry Muffins;Banana Bread;Cinnamon Rolls;Donuts Dozen;Glazed Donut;Bear Claw;Danish;"
     "Scones;Biscuits;Cornbread;Pretzel Rolls;Chocolate Chip Cookies;Sugar Cookies;Oatmeal Cookies;Brownies;"
     "Lemon Bars;Cupcakes;Birthday Cake;Wedding Cake Tasting;Cheesecake;Apple Pie;Pumpkin Pie;Pecan Pie;Cherry Pie;"
     "Carrot Cake;Red Velvet Cake;Eclairs;Cream Puffs;Macarons;Pound Cake;Gluten-Free Loaf"),
    ("butcher", "Prime Cut Butcher and Deli", "none", "fridge", 8, "cook_chop",
     "Ribeye Steak;Sirloin Steak;Filet Mignon;Ground Beef;Beef Roast;Brisket;Short Ribs;Pork Chops;Pork Ribs;"
     "Pork Shoulder;Bacon;Breakfast Sausage;Italian Sausage;Bratwurst;Hot Dogs;Ham;Whole Chicken;Chicken Breasts;"
     "Chicken Wings;Chicken Thighs;Turkey Breast;Ground Turkey;Lamb Chops;Salmon Fillet;Shrimp;Cod Fillet;Tilapia;"
     "Crab Legs;Deli Turkey;Deli Ham;Roast Beef Slices;Salami;Pepperoni;Swiss Cheese;Cheddar Cheese;Provolone;"
     "Potato Salad;Coleslaw;Sub Sandwich;Party Platter"),
    ("florist", "Petal Pushers Florist", "home", "living", 12, "chime",
     "Dozen Red Roses;Dozen Pink Roses;Mixed Bouquet;Sunflower Bouquet;Tulip Bouquet;Daisy Bouquet;Lily Bouquet;"
     "Orchid Plant;Carnations;Baby's Breath;Wildflower Bouquet;Hydrangea;Peony Bouquet;Lavender Bundle;Corsage;"
     "Boutonniere;Bridal Bouquet;Centerpiece;Funeral Wreath;Sympathy Plant;Get Well Bouquet;Birthday Bouquet;"
     "Anniversary Roses;Mother's Day Bouquet;Valentine Roses;Single Rose;Potted Rose;Succulent Garden;Bonsai Tree;"
     "Peace Lily;Snake Plant;Money Tree;Aloe Plant;Fern;Hanging Ivy;Air Plants;Flower Crown;Petals for the Aisle;"
     "Balloon and Flowers;Scented Flower Box"),
    ("bikeshop", "Spin Cycle Bike Shop", "vehicle", "garage", 20, "bike_bell",
     "Bike Helmet;Kids' Helmet;Bike Lock;Bike Lights Set;Bike Bell;Water Bottle Cage;Bike Pump;Patch Kit;Spare Tube;"
     "Bike Basket;Rear Rack;Panniers;Saddle Bag;Phone Mount;Bike Computer;Cycling Gloves;Cycling Shorts;Rain Cape;"
     "Reflective Vest;Kickstand;Training Wheels;Tandem Seat Pad;Bike Trailer for Kids;Child Bike Seat;Chain Lube;"
     "Tire Levers;Multi-Tool;Fenders;Comfort Saddle;Grips;Pedals;Bike Cover;Bike Stand;Tune-Up Service;"
     "Flat Tire Repair;Brake Adjustment;Chain Replacement;New Tires Pair;Bike Fitting;Gift Card"),
    ("farmers", "Willow Creek Farmers Market", "none", "fridge", 3, "farm_chicken",
     "Fresh Eggs Dozen;Whole Milk;Butter;Fresh Cheese;Honey;Maple Syrup;Strawberries;Blueberries;Peaches;Apples;"
     "Pears;Watermelon;Cantaloupe;Grapes;Tomatoes;Sweet Corn;Green Beans;Carrots;Potatoes;Onions;Garlic;Lettuce;"
     "Spinach;Kale;Cucumbers;Zucchini;Squash;Pumpkins;Bell Peppers;Hot Peppers;Fresh Herbs;Mushrooms;Jam;Pickles;"
     "Salsa;Apple Cider;Lemonade;Homemade Bread;Fruit Pie;Flowers"),
    ("thrift", "Second Chance Thrift Store", "clothes", "closet", 4, "hangers",
     "Used Jeans;Vintage Jacket;Sweater;Flannel Shirt;Summer Dress;Kids' Clothes Bundle;Baby Clothes Bundle;"
     "Used Shoes;Cowboy Boots;Handbag;Belt;Scarf;Costume Jewelry;Vintage Watch;Record Albums;Paperback Books;"
     "Board Game;Puzzle;Toy Bundle;Stuffed Animals;Dishes Set;Mugs;Glassware;Pots and Pans;Lamp;Picture Frame;"
     "Vintage Radio;Old Typewriter;Cassette Tapes;DVDs;Chair;Side Table;Bookshelf;Mirror;Blankets;Curtains;"
     "Halloween Costume;Prom Dress;Suit Jacket;Mystery Bag"),
    ("fabric", "Stitch and Sew Fabric", "clothes", "hall", 6, "page_turn",
     "Cotton Fabric;Flannel Fabric;Fleece Fabric;Denim Fabric;Silk Fabric;Satin Fabric;Lace Fabric;Velvet Fabric;"
     "Quilting Cotton;Minky Fabric;Felt;Burlap;Canvas;Vinyl;Upholstery Fabric;Thread Set;Buttons;Zippers;Snaps;Elastic;"
     "Ribbon;Trim;Bias Tape;Needles;Pins;Pincushion;Fabric Scissors;Rotary Cutter;Cutting Mat;Measuring Tape;"
     "Talking Measuring Tape;Sewing Patterns;Sewing Machine;Serger;Iron;Dress Form;Quilt Batting;Pillow Stuffing;"
     "Embroidery Floss;Needle Threader"),
    ("hobby", "Model Train and Hobby Shop", "toys", "garage", 15, "train",
     "Model Train Starter Set;Train Track Pack;Locomotive;Boxcar;Caboose;Train Station Model;Model Trees;Scenery Grass;"
     "Model Car Kit;Model Airplane Kit;Model Ship Kit;Rocket Kit;RC Car;RC Truck;RC Helicopter;Drone;Glue and Paints;"
     "Hobby Knife;Magnifier Lamp;Paint Brushes;Diecast Car;Slot Car Set;Puzzle 1000 Pieces;3D Puzzle;Chess Set;"
     "Checkers;Backgammon;Card Shuffler;Poker Chips;Coin Collecting Kit;Stamp Collecting Kit;Rock Tumbler;"
     "Telescope;Microscope;Magic Kit;Juggling Balls;Yo-Yo;Kite Kit;Ham Radio Starter;Gift Card"),
]


# ---------------------------------------------------------------------------
# Bright Path: a store for blind and low vision shoppers. 160 products in 8 categories.
# ---------------------------------------------------------------------------
BLIND_STORE_NAME = "Bright Path Blind and Low Vision Shop"
BLIND_CATEGORIES = [
    ("Reading and braille", 30, "page_turn",
     "Perkins Brailler;Braille Slate and Stylus;Braille Paper Ream;Braille Alphabet Card;Learn Braille Kit;"
     "Braille Bible;Braille Cookbook;Braille Novel Set;Twin Vision Picture Book;Braille Uno Cards;Braille Calendar;"
     "Braille Dymo Labeler;Braille Label Tape;Refreshable Braille Display;Braille Note-Taker;Braille Magazine Subscription;"
     "Braille Music Primer;Braille Bookmark Set;Tactile Graphics Kit;Large Print Dictionary"),
    ("Talking tech and apps", 80, "computer_on",
     "Talking Book Player;Digital Audio Player;Smart Speaker with Screen Reader Skills;Screen Reader Training Course;"
     "Talking Calculator;Talking Scientific Calculator;Talking Clock;Talking Alarm Clock;Talking Watch;Braille Watch;"
     "Vibrating Watch;Talking Color Identifier;Talking Money Identifier;Light Detector;OCR Reading Pen;Portable Video Magnifier;"
     "Desktop Video Magnifier;Smart Glasses with AI Reader;Bluetooth Keyboard for Phones;Big-Button Talking Phone"),
    ("Kitchen and cooking", 20, "dishes",
     "Talking Kitchen Scale;Talking Meat Thermometer;Talking Microwave;Liquid Level Indicator;Bump Dots;"
     "Large Print Measuring Cups;Tactile Measuring Spoons;Long Oven Mitts;Cut-Resistant Gloves;Knife Guide;"
     "Talking Timer;Boil Alert Disk;Raised-Line Cutting Board;Talking Food Label Reader;Pour Spout Set;"
     "Egg Separator;Jar Opener;High Contrast Dinner Plates;Contrast Cutting Mats;Tactile Oven Dial Markers"),
    ("Mobility and travel", 60, "footstep",
     "White Cane, Folding;White Cane, Rigid;Roller Ball Cane Tip;Marshmallow Cane Tip;Support Cane;Cane Holder Clip;"
     "Talking GPS Navigator;Tactile Compass;Talking Compass;Reflective Vest;Guide Dog Harness Cover;Travel Wallet;"
     "Tactile Map Kit;Audible Luggage Tag;Bright Luggage Strap;Sound-Locating Key Finder;Talking Pedometer;"
     "Bus Pass Holder with Braille;Rain Poncho with Reflectors;Orientation and Mobility Lesson Pack"),
    ("Health and personal care", 25, "vitamins",
     "Talking Blood Pressure Monitor;Talking Thermometer;Talking Glucose Meter;Talking Bathroom Scale;Talking Pill Bottle Labels;"
     "Braille Pill Organizer;Pill Bottle Magnifier;Tactile Insulin Pen Guide;Talking Pulse Oximeter;Easy-Thread Needles;"
     "Talking Hearing Aid Battery Tester;Large Print Medicine Labels;Lighted Nail Clipper;Tactile Toothpaste Dispenser;"
     "Bump Dot Makeup Labels;Raised-Dot Hairbrush;Magnifying Mirror;Talking Blood Oxygen Ring;Medication Reminder Watch;"
     "Emergency Medical ID Bracelet"),
    ("Games, toys and fun", 18, "toy_squeak",
     "Braille Playing Cards;Large Print Playing Cards;Tactile Chess Set;Tactile Checkers;Braille Scrabble;Braille Monopoly;"
     "Tactile Tic-Tac-Toe;Talking Trivia Game;Beep Ball;Goalball with Bells;Audible Soccer Ball;Bell Ball for Kids;"
     "Tactile Puzzle;Textured Dominoes;Braille Dice;Musical Bop-It;Accessible Audio Game Pack;Tactile Coloring Book;"
     "Scented Markers;Braille Lego-Style Bricks"),
    ("Clothing, money and home organization", 12, "drawer_open",
     "Braille Clothing Tags;Clothing Color Buttons;Sock Sorters;Tactile Laundry Labels;Money Organizer Wallet;"
     "Bill Folding Guide;Coin Holder;Signature Guide;Writing Guide;Check Writing Guide;Bold-Line Notebook;"
     "20/20 Bold Pens;Tactile Envelope Guide;Bump Dot Appliance Markers;Tactile Light Switch Covers;"
     "Large Print Address Book;Talking Photo Album;Voice Recorder for Labels;Tactile Thermostat Cover;Talking Key Holder"),
    ("Learning, music and work", 35, "class_book",
     "Braille Music Stand;Large Print Sheet Music;Tactile Ruler;Talking Tape Measure;Tactile Geometry Kit;"
     "Raised-Line Drawing Board;Braille Periodic Table;Tactile Globe;Talking Dictionary;Abacus for the Blind;"
     "Talking Typing Tutor;Keyboard Braille Stickers;Large Print Keyboard;Screen Magnifier Software;"
     "Job Interview Coaching Session;Tactile Anatomy Model;Braille Flash Cards;Tactile Solar System;"
     "Audio Described Movie Pass;Accessible Cooking Class"),
]

# ---------------------------------------------------------------------------
# 2.22.0: Touch and Tone, a second store only for blind and low vision shoppers: 200 products,
# none of them the same as Bright Path's. (category, base price, sound, "20 products")
# ---------------------------------------------------------------------------
TOUCH_TONE_NAME = "Touch and Tone Blind Living Store"
TOUCH_TONE_CATEGORIES = [
    ("Fun and games", 20, "toy_squeak",
     "Braille Bingo Set;Tactile Connect Four;Braille Sudoku Book;Talking Word Puzzle Game;Audio Escape Room Game;"
     "Braille Rummy Tiles;Tactile Backgammon;Braille Yahtzee;Talking Hangman Game;Tactile Mancala Board;"
     "Braille Crossword Book;Audio Mystery Party Game;Tactile Jigsaw with Raised Edges;Braille Go Fish Cards;"
     "Talking Quiz Buzzer Set;Tactile Battleship;Audio Adventure Story Cards;Braille Trivia Cards;"
     "Sound Memory Matching Game;Tactile Labyrinth Marble Maze"),
    ("Toys for blind and low vision children", 18, "child_giggle",
     "Jingle Bell Rattle Ball;Textured Sensory Ball Set;Talking Plush Puppy;Braille Alphabet Blocks;Tactile Shape Sorter;"
     "Musical Activity Cube;Light-Up Vibrating Toy;Braille Name Puzzle;Talking Farm Animal Barn;Crinkle Texture Book;"
     "Squeaky Textured Animals;Sound Tube Set;Braille Counting Bears;Talking Learning Globe for Kids;"
     "Vibrating Sensory Pillow;Tactile Story Bag;Musical Walker Toy;Bell-Filled Bean Bags;Raised-Line Picture Cards;"
     "Talking Toy Cash Register"),
    ("Sports, outdoors and fitness", 40, "footstep",
     "Beeping Kickball;Bell Basketball;Audible Frisbee;Tandem Bicycle;Running Guide Tether;Talking Fitness Tracker;"
     "Beeping Base Set;Bell Volleyball;Showdown Table Tennis Set;Talking Exercise Bike;Tactile Yoga Mat;"
     "Talking Jump Rope Counter;Audible Bowling Guide Rail;Beeping Swim Lane Marker;Tactile Golf Putting Guide;"
     "Talking Hiking Pedometer;Audible Archery Target;Bell Hula Hoop;Talking Treadmill;Blindfold Goggles for Goalball"),
    ("Smart home and talking gadgets", 60, "computer_on",
     "Talking Thermostat;Talking Smoke Alarm;Talking Doorbell;Talking Caller ID Box;Voice-Controlled Light Bulbs;"
     "Talking Weather Station;Talking Radio with Big Buttons;Talking Remote Control;Smart Plug with Voice;"
     "Talking Air Quality Monitor;Vibrating Doorbell Alert;Talking Water Leak Alarm;Talking Indoor Thermometer;"
     "Talking Package Scale;Smart Speaker Braille Stickers;Talking Night Light;Talking Fridge Alarm;"
     "Voice-Activated Fan;Talking Humidity Meter;Talking Moon Phase Clock"),
    ("Kitchen, cleaning and laundry", 20, "dishes",
     "Talking Coffee Maker;Talking Air Fryer;Talking Rice Cooker;Tactile Spice Labels;Braille Recipe Cards;"
     "Talking Can Opener;Beeping Kettle;Talking Pressure Cooker;Raised-Dot Stove Knobs;Tactile Washer Dial Overlay;"
     "Talking Laundry Color Sorter;Braille Detergent Labels;Bell Dryer Alert;Talking Dishwasher Guide;"
     "Tactile Dish Rack Markers;Long-Handled Sink Brush;Spill-Proof Pitcher;Talking Freezer Thermometer;"
     "Tactile Food Storage Lids;Tactile Coffee Scoop Set"),
    ("Getting around and travel", 45, "train",
     "Talking Bus Stop Finder;Sonar Mobility Cane;Vibrating Obstacle Detector;Talking Travel Alarm;"
     "Braille Passport Cover;Audible Suitcase Locator;Talking Luggage Scale;Tactile Airport Map Set;"
     "Braille Hotel Room Labels;Talking Travel Converter;Beeping Car Finder;Tactile Subway Map;"
     "Cane Tip Variety Pack;Glow Cane Wrap;Travel Cane Case;Talking Ride Share Button;"
     "Braille Emergency Contact Card;Talking Street Crossing Trainer;Tactile Trail Markers;Weatherproof Cane Grip"),
    ("Reading, writing and braille", 30, "page_turn",
     "Braille Embosser for Home;Braille Pocket Slate;Electronic Braille Writer;Braille Greeting Card Kit;"
     "Braille Journal;Braille Poetry Collection;Braille Children's Storybook;Braille Atlas;Braille Recipe Book;"
     "Braille Hymnal;Braille Notepad;Braille Eraser;Braille Sticker Labels;Talking Bookmark;"
     "Audio Book Subscription Card;Braille Diary with Lock;Braille Postcards;Braille Comic Book;"
     "Braille Sheet Protectors;Braille Writing Starter Set"),
    ("Crafts, music and hobbies", 25, "music_box",
     "Tactile Knitting Kit;Braille Crochet Patterns;Talking Sewing Machine Guide;Self-Threading Needles;"
     "Tactile Painting Kit;Scented Clay Set;Raised-Line Stencils;Tactile Bead Kit;Braille Guitar Chord Book;"
     "Talking Guitar Tuner;Talking Metronome;Large Print Piano Stickers;Tactile Drum Pad;Braille Harmonica Book;"
     "Talking Garden Moisture Meter;Tactile Seed Packets;Raised-Bed Garden Kit;Textured Pottery Tools;"
     "Talking Model Kit;Audio Described Art Class"),
    ("Beauty, health and self care", 25, "vitamins",
     "Talking Hair Dryer Guide;Tactile Makeup Palette;Braille Lipstick Labels;Talking Body Fat Scale;"
     "Talking Sleep Tracker;Tactile Nail Polish Guide;Talking Electric Toothbrush;Braille Perfume Labels;"
     "Talking Hearing Test Kit;Tactile Shaving Guide;Talking Step Counter Bracelet;Vibrating Medication Alarm;"
     "Braille Vitamin Organizer;Talking Ear Thermometer;Tactile Contact Lens Case;Talking Blood Sugar Log;"
     "Large Print Health Journal;Magnifying Makeup Mirror with Light;Talking Massage Chair Remote;Tactile Spa Kit"),
    ("Guide dogs, pets and gifts", 30, "pet_toy",
     "Guide Dog Reflective Leash;Guide Dog Rain Coat;Guide Dog Booties;Guide Dog Cooling Vest;Guide Dog Travel Bowl;"
     "Guide Dog ID Patch;Guide Dog Treat Pouch;Guide Dog Grooming Kit;Talking Pet Feeder;Bell Cat Collar;"
     "Beeping Pet Toy Ball;Talking Pet Tracker;Braille Gift Card;Braille Christmas Ornament;Braille Jewelry Charm;"
     "Braille Coffee Mug;Tactile Family Photo Frame;Braille Birthday Card Set;Talking Picture Frame;"
     "Blind Pride Pin Set"),
]


def build_touch_tone_store():
    items = []
    for cat, base, sound, products in TOUCH_TONE_CATEGORIES:
        for i, p in enumerate(_split(products)):
            items.append({"name": p, "price": _price(base, i, 1.0), "desc": f"{cat.capitalize()}. Made for blind and low vision people.",
                          "category": cat, "sound": sound})
    return _store("touchtone", TOUCH_TONE_NAME, "Blind and low vision products", "chime", "none", items, "blind")


# ---------------------------------------------------------------------------
# Velvet Rose: an adults-only bedroom boutique (18 and older). Item names are tasteful.
# ---------------------------------------------------------------------------
ADULT_STORE_NAME = "Velvet Rose Adult Boutique (18 and over)"
ADULT_ITEMS = [
    ("Massage Oil, Vanilla", 18), ("Massage Oil, Warming", 20), ("Massage Candle", 24), ("Silk Blindfold", 15),
    ("Feather Tickler", 12), ("Satin Sheet Set", 65), ("Rose Petals for Two", 10), ("Bath Bombs for Two", 22),
    ("Couples Card Game", 16), ("Couples Dice Game", 9), ("Romantic Date Night Box", 45), ("Lace Teddy", 38),
    ("Satin Chemise", 34), ("Silk Robe", 55), ("Men's Silk Boxers", 28), ("Thigh-High Stockings", 14),
    ("Corset", 60), ("Garter Set", 26), ("Personal Lubricant", 12), ("Flavored Lubricant", 13),
    ("Personal Massager", 45), ("Couples Massager", 70), ("Wand Massager", 60), ("Vibrating Bullet", 25),
    ("Plush Handcuffs", 15), ("Satin Restraints", 22), ("Under-Bed Restraint Kit", 40), ("Leather Paddle", 30),
    ("Body Paint, Chocolate", 15), ("Edible Body Powder", 14), ("Pheromone Cologne", 32), ("Love Coupons Book", 8),
    ("Sensual Playlist Speaker", 35), ("Mood Lighting Bulb", 18), ("Lingerie Gift Card", 50), ("Toy Cleaner", 9),
    ("Discreet Storage Case", 28), ("Intimacy Guide Book", 20), ("Massage Stones Set", 30), ("Champagne Flutes Pair", 24),
]


# ---------------------------------------------------------------------------
def _split(s):
    return [x.strip() for x in s.split(";") if x.strip()]


def _price(base, i, mult):
    return max(1, round(base * (0.6 + (i % 10) * 0.13) * mult))


def _store(sid, name, kind, sound, colors, items, dept=""):
    return {"id": sid, "name": name, "kind": kind, "sound": sound, "colors": colors, "dept": dept, "items": items}


TIER_WORD = {"budget": "Value", "everyday": "Classic", "premium": "Deluxe", "designer": "Luxury"}


def store_products(did, tier):
    """2.22.0: the 40 products one store sells. The everyday store keeps the first list;
    the other 3 stores have their own (mall_catalog.CATALOG). Returns (specialty, names)."""
    dept = DEPT[did]
    if tier == "everyday" or did not in mall_catalog.CATALOG:
        return "everyday favorites", _split(dept[7])
    spec, names = mall_catalog.CATALOG[did][tier]
    return spec, _split(names)


def _unique_names(did, used=None):
    """Product names for each store of a department, with no name sold by two stores.
    Pass one shared `used` set to keep names unique across the whole mall."""
    used = set() if used is None else used
    out = {}
    for tier in ("everyday", "budget", "premium", "designer"):
        spec, names = store_products(did, tier)
        fixed = []
        for n in names:
            name = n
            if name.lower() in used:
                name = f"{TIER_WORD[tier]} {n}"
            if name.lower() in used:
                name = f"{n} ({DEPT[did][1]})"
            if name.lower() in used:
                name = f"{TIER_WORD[tier]} {n} ({DEPT[did][1]})"
            k = 2
            while name.lower() in used:
                name = f"{TIER_WORD[tier]} {n} {k}"
                k += 1
            used.add(name.lower())
            fixed.append(name)
        out[tier] = (spec, fixed)
    return out


def build_mall_stores():
    stores, used = [], set()
    for did, dname, colors, _place, base, sound, names, _products in DEPARTMENTS:
        lists = _unique_names(did, used)
        for t, (tier, mult, words) in enumerate(TIERS):
            sname = names.split("|")[t]
            spec, plist = lists[tier]
            items = [{"name": p, "price": _price(base, i + t * 3, mult),
                      "desc": f"{words}. {dname.capitalize()}, {spec}."}
                     for i, p in enumerate(plist)]
            st = _store(f"{did}_{tier}", sname, dname.capitalize(), sound, colors, items, did)
            st["specialty"] = spec
            stores.append(st)
    return stores


def build_main_street():
    out = []
    for sid, name, colors, _place, base, sound, products in MAIN_STREET:
        items = [{"name": p, "price": _price(base, i, 1.0), "desc": f"From {name}."} for i, p in enumerate(_split(products))]
        out.append(_store(sid, name, "Main Street shop", sound, colors, items, sid))
    return out


def build_blind_store():
    items = []
    for cat, base, _sound, products in BLIND_CATEGORIES:
        for i, p in enumerate(_split(products)):
            items.append({"name": p, "price": _price(base, i, 1.0), "desc": f"{cat.capitalize()}.", "category": cat})
    return _store("brightpath", BLIND_STORE_NAME, "Blind and low vision products", "page_turn", "none", items, "blind")


def build_adult_store():
    items = [{"name": n, "price": p, "desc": "Adults only. Shipped in a plain, discreet bag.", "adult": True}
             for n, p in ADULT_ITEMS]
    return _store("velvetrose", ADULT_STORE_NAME, "Adults only bedroom boutique", "chime", "clothes", items, "adult")


# Where things from the new stores belong at home (home_life uses these too).
def store_places():
    out = {}
    for d in DEPARTMENTS:
        for tier, _m, _w in TIERS:
            out[f"{d[0]}_{tier}"] = d[3]
    for m in MAIN_STREET:
        out[m[0]] = m[3]
    out["brightpath"] = "desk"
    out["touchtone"] = "desk"
    out["velvetrose"] = "dresser"
    return out


# Existing stores get topped up to 40 products from the department that fits them.
TOP_UP = {"furniture": "furniture", "clothing": "womens", "shoes": "shoes", "sports": "sports", "tech": "electronics",
          "jewelry": "jewelry", "books": "books", "lingerie": "sleepwear", "bath": "bath", "toys": "toys",
          "baby": "babywear", "kids": "kidswear", "beauty": "beauty", "music": "audio", "games": "videogames",
          "home": "kitchen", "eyewear": "eyewear", "candy": "candy", "party": "party", "phones": "phones",
          "hardware": "hardware", "pharmacy": "health", "garden": "garden", "appliances": "appliances",
          "auto": "autoacc", "office": "office", "dollar": "party", "farm_supply": "garden", "yeah": "gifts",
          "kitchen": "kitchen", "pcplanet": "electronics", "grocery": "gourmet", "autoparts": "autoacc",
          "liquor": "gourmet", "spa": "bath"}
DEPT = {d[0]: d for d in DEPARTMENTS}


def top_up(store, want=40):
    d = DEPT.get(TOP_UP.get(store["id"], ""))
    if not d:
        return
    store.setdefault("colors", d[2])
    have = {i["name"] for i in store["items"]}
    for i, p in enumerate(_split(d[7])):
        if len(store["items"]) >= want:
            break
        if p not in have:
            store["items"].append({"name": p, "price": _price(d[4], i, 1.0), "desc": f"{d[1].capitalize()}."})


def colors_for(store):
    return COLORS.get(store.get("colors", "none"), [])


def install(cl, home_life=None):
    """Add the new stores to the game's mall and Main Street lists (only once)."""
    if getattr(cl, "_mall_world", False):
        return
    cl._mall_world = True
    for s in cl.MALL_STORES + cl.TOWN_SHOPS:
        top_up(s)
    cl.MALL_STORES.extend(build_mall_stores() + [build_blind_store(), build_touch_tone_store(), build_adult_store()])
    cl.TOWN_SHOPS.extend(build_main_street())
    if home_life is not None:
        home_life.STORE_PLACES.update(store_places())
        home_life.STORE_ONLY.update(s for s in store_places() if not s.startswith(("womens", "mens", "kidswear",
                                                                                    "athletic", "outerwear", "gourmet",
                                                                                    "farmers", "thrift")))


def shop_label(s):
    """Name for the shop chooser, with the department and the store's specialty."""
    spec = s.get("specialty")
    return f"{s['name']} ({s['kind']}, {spec})" if spec else f"{s['name']} ({s['kind']})"


def departments(stores):
    """Department names in store order, for the Department chooser."""
    seen = []
    for s in stores:
        if s["kind"] not in seen:
            seen.append(s["kind"])
    return seen
