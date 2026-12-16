# Open World - Copyright Carol Weeks and Joshua Hildebrand - AGPL-3.0-or-later
"""2.22.0: every one of the 160 mall stores sells its own 40 products.

Each department has 4 stores. The "everyday" store keeps the department's first list in
mall_world.DEPARTMENTS; the budget, premium and designer stores each have their own specialty
and their own 40 products below. No GTK here.
"""

# department id: {tier: (specialty, "40 products separated by ;")}
CATALOG = {
    "womens": {
        "budget": ("casual basics", "Cotton Crew Tee;Ribbed Tank;Pull-On Shorts;Bike Shorts;Jersey Skirt;Knit Pajama Pants;Flannel Shirt;"
                   "Fleece Pullover;Basic Cardigan;Cropped Hoodie;Mom Jeans;Straight Jeans;Ponte Pants;Cotton Sundress;"
                   "T-Shirt Dress;Smocked Top;Henley Tee;Long-Sleeve Tee;Camisole;Bandeau Top;Denim Shorts;Cargo Pants;"
                   "Sweatpants;Thermal Top;Zip Hoodie;Quarter-Zip Pullover;Tie-Front Shirt;Babydoll Top;Swing Dress;"
                   "Skater Skirt;Jersey Maxi Skirt;Utility Jacket;Chambray Shirt;Waffle Knit Top;Bodysuit;Tube Top;"
                   "Linen Shorts;Paperbag Pants;Pocket Tee;Lounge Romper"),
        "premium": ("workwear and special occasions", "Silk Shell Top;Crepe Sheath Dress;Tailored Trousers;Wool Pencil Skirt;"
                    "Merino Turtleneck;Double-Breasted Blazer;Trench-Style Dress;Satin Midi Skirt;Pleated Palazzo Pants;"
                    "Bow Blouse;Wrap Blouse;Ruffle Hem Dress;Fit and Flare Dress;Tweed Jacket;Boucle Skirt;"
                    "Cigarette Pants;Bridesmaid Dress;Mother of the Bride Dress;Sequin Party Top;Velvet Blazer;"
                    "Beaded Cocktail Dress;Lace Sheath Dress;One-Shoulder Dress;Halter Jumpsuit;Belted Shirtdress;"
                    "Linen Wide-Leg Pants;Peplum Top;Cape Blazer;Knit Midi Dress;Pintuck Blouse;Chiffon Maxi Dress;"
                    "Tiered Maxi Skirt;Embroidered Tunic;Faux Leather Skirt;Corduroy Pants;Cable Knit Sweater;"
                    "Tuxedo Pants;Pleated Midi Dress;Slip Dress;Kimono Jacket"),
        "designer": ("couture and luxury", "Silk Charmeuse Gown;Hand-Beaded Evening Gown;Couture Ball Gown;Cashmere Wrap Coat;"
                     "Silk Pajama Set;Tailored Couture Suit;Embroidered Organza Dress;Lace Couture Gown;Feather Trim Dress;"
                     "Crystal Mesh Dress;Silk Velvet Gown;Duchess Satin Skirt;Pure Cashmere Cardigan;Vicuna Wool Scarf Wrap;"
                     "Silk Crepe Jumpsuit;Draped Jersey Gown;Pleated Silk Skirt;Brocade Jacket;Tulle Midi Skirt;"
                     "Hand-Painted Silk Dress;Leather Biker Jacket;Suede Midi Skirt;Silk Twill Blouse;Mohair Sweater;"
                     "Alpaca Poncho;Haute Couture Wedding Gown;Embellished Cape;Silk Kaftan;Lambskin Trousers;"
                     "Cashmere Lounge Set;Sculpted Corset Top;Mikado Gown;Pearl-Trimmed Cardigan;Couture Tweed Set;"
                     "Satin Opera Coat;Asymmetric Silk Dress;Chantilly Lace Blouse;Pleated Lame Gown;Sequin Column Gown;"
                     "Silk Organza Blouse"),
    },
    "mens": {
        "budget": ("casual and work basics", "Pocket Tee Pack;Tank Top Pack;Cargo Shorts;Basketball Shorts;Fleece Hoodie;Crew Sweatshirt;"
                   "Work Pants;Carpenter Jeans;Relaxed Fit Jeans;Thermal Henley;Long-Sleeve Pocket Tee;Camp Shirt;"
                   "Chambray Work Shirt;Denim Work Shirt;Flannel Lined Jacket;Canvas Work Jacket;Hooded Sweatshirt Vest;"
                   "Sweatpants;Track Pants;Board Shorts;Swim Trunks;Muscle Tee;Ringer Tee;Baseball Tee;Zip Fleece Jacket;"
                   "Quilted Vest;Hi-Vis Safety Shirt;Coveralls;Bib Overalls;Pajama Pants;Lounge Shorts;Jogger Shorts;"
                   "Utility Pants;Ripstop Cargo Pants;Chore Coat;Waffle Henley;Raglan Tee;Fishing Shirt;Gym Shorts;"
                   "Mesh Jersey"),
        "premium": ("office and weekend", "Slim Fit Suit;Sport Coat;Wool Dress Trousers;Merino Quarter-Zip;Cashmere-Blend Sweater;"
                    "Tailored Chinos;Linen Shirt;Seersucker Shirt;Performance Dress Shirt;Non-Iron Oxford;Twill Overshirt;"
                    "Suede Bomber Jacket;Wool Peacoat;Waxed Cotton Jacket;Shawl Collar Cardigan;Cable Knit Sweater;"
                    "Corduroy Trousers;Wool Vest;Tuxedo;Dinner Jacket;Pleated Trousers;Club Collar Shirt;Linen Blazer;"
                    "Herringbone Blazer;Rugby Shirt;Selvedge Denim Jeans;Pique Polo;Knit Polo;Cuban Collar Shirt;"
                    "Harrington Jacket;Field Jacket;Trench Coat;Topcoat;Merino Crewneck;Golf Polo;Performance Chinos;"
                    "Flat Front Shorts;Seersucker Suit;Tweed Sport Coat;Fair Isle Sweater"),
        "designer": ("bespoke tailoring and luxury", "Bespoke Three-Piece Suit;Made-to-Measure Tuxedo;Cashmere Overcoat;Vicuna Sport Coat;"
                     "Sea Island Cotton Shirt;Silk Dressing Gown;Hand-Stitched Blazer;Double-Breasted Chalk Stripe Suit;"
                     "Shearling Coat;Lambskin Leather Jacket;Suede Trucker Jacket;Cashmere Hoodie;Silk Knit Polo;"
                     "Linen Bespoke Suit;Velvet Smoking Jacket;Morning Coat;White Tie Tailcoat;Cashmere Turtleneck;"
                     "Hand-Knit Aran Sweater;Silk Pocket Square Set;Mother-of-Pearl Button Shirt;Japanese Denim Jeans;"
                     "Silk Pajamas;Alpaca Cardigan;Tailored Wool Flannel Trousers;Mohair Suit;Seersucker Bespoke Jacket;"
                     "Silk Bomber Jacket;Cashmere Track Suit;Couture Field Jacket;Python-Print Shirt;Linen Safari Jacket;"
                     "Bespoke Waistcoat;Cashmere Vest;Herringbone Overcoat;Silk Tuxedo Shirt;Hand-Rolled Collar Shirt;"
                     "Loro Wool Chinos;Vicuna Scarf;Brushed Cashmere Shirt Jacket"),
    },
    "kidswear": {
        "budget": ("play clothes", "Graphic Tee 3-Pack;Play Shorts;Jogger Pants;Leggings 2-Pack;Fleece Hoodie;Zip Sweatshirt;"
                   "Pull-On Jeans;Cotton Sundress;Tank Top Pack;Pajama Set;Rash Guard;Swim Trunks;One-Piece Swimsuit;"
                   "Sock 6-Pack;Underwear 5-Pack;Fleece Pants;Thermal Top;Raincoat;Puffer Vest;Knit Beanie;Mittens;"
                   "Sun Hat;Basketball Shorts;Soccer Jersey;Skort;Ruffle Top;Henley Shirt;Overall Shorts;Bike Shorts;"
                   "Twirl Skirt;Tie-Dye Tee;Camp Shirt;Cargo Pants;Pocket Tee;Long-Sleeve Tee;Waffle Pajamas;"
                   "Sleep Shorts;Romper;Pullover Sweater;Fleece Jacket"),
        "premium": ("school and dress-up days", "School Uniform Polo;Uniform Khakis;Plaid Jumper;Pleated Uniform Skirt;Cardigan Sweater;"
                    "Boys Dress Shirt;Clip-On Tie;Boys Blazer;Boys Suit;Flower Girl Dress;Tulle Party Dress;"
                    "Velvet Holiday Dress;Sweater Vest;Chino Pants;Button-Down Shirt;Peacoat;Wool Coat;Corduroy Pants;"
                    "Smocked Dress;Embroidered Blouse;Tights 3-Pack;Knee Socks;Dress Shorts;Suspenders;Bow Tie Set;"
                    "Christening Outfit;First Communion Dress;Ring Bearer Suit;Holiday Pajamas;Matching Family Pajamas;"
                    "Denim Jacket;Quilted Jacket;Cable Knit Sweater;Rugby Shirt;Party Leggings;Sequin Top;Tutu Skirt;"
                    "Linen Shirt;Seersucker Shorts;Knit Polo"),
        "designer": ("luxury children's fashion", "Cashmere Kids Sweater;Silk Party Dress;Hand-Smocked Heirloom Dress;Kids Tuxedo;"
                     "Wool Kids Overcoat;Shearling Kids Jacket;Velvet Kids Blazer;Cashmere Hat and Mittens;"
                     "Liberty Print Dress;Organic Pima Pajamas;Kids Leather Jacket;Designer Puffer Coat;Couture Flower Girl Gown;"
                     "Linen Kids Suit;Merino Kids Cardigan;Embroidered Kids Robe;Silk Kids Pajamas;Kids Trench Coat;"
                     "Tweed Kids Jacket;Hand-Knit Fair Isle Sweater;Kids Cape Coat;Tulle Ball Gown;Sailor Suit;"
                     "Monogrammed Bathrobe;Designer Kids Jeans;Logo Hoodie;Designer Track Suit;Kids Ski Suit;"
                     "Cashmere Kids Joggers;Silk Kids Tie;Lace Christening Gown;Kids Kilt Outfit;Pleated Silk Skirt;"
                     "Kids Duffle Coat;Kids Cashmere Poncho;Embellished Party Cardigan;Kids Velvet Dress;Kids Suede Jacket;"
                     "Hand-Embroidered Kids Shirt;Kids Couture Tutu"),
    },
    "babywear": {
        "budget": ("everyday baby basics", "Bodysuit 5-Pack;Sleeper 3-Pack;Footed Pants;Baby Socks 6-Pack;Burp Cloths 5-Pack;"
                   "Receiving Blankets;Bibs 7-Pack;Mittens;Baby Cap;Washcloths 10-Pack;Hooded Towel;Gown 2-Pack;"
                   "Training Pants;Swim Diapers;Diaper Pack;Baby Wipes Bulk;Pacifiers 2-Pack;Teething Ring;Sippy Cup;"
                   "Plastic Bottles 3-Pack;Bottle Brush;Baby Spoons;Snack Cup;Bath Toys;Stroller Fan;Baby Shampoo;"
                   "Diaper Rash Cream;Changing Pad Liners;Fleece Sleeper;Cotton Romper;Sun Hat;Baby Jogger Pants;"
                   "Onesie Extender;Crib Sheet;Drool Bibs;Baby Leggings;Cardigan;Snowsuit;Car Seat Cover;Rattle Set"),
        "premium": ("nursery gear", "Convertible Car Seat;Infant Car Seat;Jogging Stroller;Travel System;Umbrella Stroller;"
                    "Baby Carrier;Wrap Carrier;Pack and Play;Bassinet;Baby Swing;Bouncer Seat;High Chair;Booster Seat;"
                    "Baby Monitor with Sound;Sound Machine;Diaper Pail;Changing Table;Baby Bathtub;Bottle Warmer;"
                    "Bottle Sterilizer;Breast Pump;Nursing Pillow;Glass Bottles Set;Diaper Bag Backpack;Activity Gym;"
                    "Walker;Jumper;Baby Gate;Outlet Covers;Cabinet Locks;Sleep Sack;Swaddle Set;Muslin Blankets;"
                    "Crib Mattress;Travel Crib;Stroller Organizer;Car Window Shade;Baby Food Maker;Bath Thermometer;"
                    "Rocking Glider"),
        "designer": ("heirloom baby luxury", "Cashmere Baby Blanket;Silk Baby Bonnet;Hand-Knit Christening Set;Heirloom Silver Rattle;"
                     "Sterling Baby Cup;Designer Diaper Bag;Luxury Pram;Hand-Smocked Baby Dress;Organic Cotton Layette;"
                     "Cashmere Baby Booties;Monogrammed Baby Robe;Merino Sleep Sack;Silk Swaddle;Hand-Carved Wooden Rattle;"
                     "Linen Baby Romper;Baby Shearling Booties;Designer Baby Snowsuit;Cashmere Baby Cardigan;"
                     "Heirloom Christening Gown;Silver Baby Spoon;Engraved Silver Frame;Baby Pearl Bracelet;"
                     "Luxury Bassinet;Designer Car Seat;Hand-Painted Mobile;Velvet Baby Dress;Baby Peacoat;"
                     "Bamboo Baby Pajamas;Heirloom Baby Quilt;Lambskin Play Rug;Baby Leather Moccasins;"
                     "Designer Baby Sunglasses;Silk Teething Toy;Gold-Plated Baby Brush Set;Cashmere Baby Hat;"
                     "Luxury Changing Mat;Designer Stroller Blanket;Hand-Embroidered Bibs;Baby Silk Kimono;Baby Pram Suit"),
    },
    "shoes": {
        "budget": ("everyday shoes for the family", "Canvas Slip-Ons;Flip Flops;Slide Sandals;Foam Clogs;Water Shoes;Canvas High-Tops;"
                   "Kids Light-Up Sneakers;Velcro Sneakers;Rain Boots;Snow Boots;House Slippers;Moccasin Slippers;"
                   "Ballet Flats;Jelly Sandals;Espadrilles;Gym Sneakers;Walking Shoes;Work Sneakers;Non-Slip Work Shoes;"
                   "Steel Toe Boots;Basic Pumps;Wedge Sandals;Platform Flip Flops;Kids Sandals;Toddler First Shoes;"
                   "Boat Shoes;Loafers;Chukka Boots;Ankle Booties;Faux Fur Boots;Sport Sandals;Mary Janes;"
                   "Mesh Running Shoes;Skate Shoes;Hiking Sneakers;Clog Sandals;Shower Shoes;Memory Foam Slippers;"
                   "Insoles 2-Pack;Shoe Laces Pack"),
        "premium": ("leather and comfort shoes", "Leather Oxfords;Brogues;Wingtips;Penny Loafers;Driving Moccasins;Leather Chelsea Boots;"
                    "Suede Desert Boots;Cowboy Boots;Riding Boots;Knee-High Leather Boots;Leather Ankle Boots;"
                    "Orthopedic Walking Shoes;Wide Width Comfort Shoes;Diabetic Comfort Shoes;Arch Support Sandals;"
                    "Leather Mules;Block Heel Pumps;Slingback Heels;Peep Toe Heels;Kitten Heels;Leather Sandals;"
                    "Leather Boat Shoes;Monk Strap Shoes;Leather Sneakers;Suede Sneakers;Waterproof Hiking Boots;"
                    "Leather Work Boots;Wellington Boots;Shearling Lined Boots;Dance Shoes;Tap Shoes;Ballet Slippers;"
                    "Golf Shoes;Bowling Shoes;Leather Slippers;Tassel Loafers;Lace-Up Booties;Western Booties;"
                    "Shoe Care Kit;Cedar Shoe Trees"),
        "designer": ("luxury footwear", "Red-Sole Stilettos;Crystal-Embellished Heels;Satin Bridal Heels;Italian Calfskin Oxfords;"
                     "Hand-Welted Dress Boots;Alligator Loafers;Python Ankle Boots;Velvet Slippers;Embroidered Smoking Slippers;"
                     "Suede Over-the-Knee Boots;Patent Leather Pumps;Designer Platform Sandals;Gold Strappy Sandals;"
                     "Luxury Leather Sneakers;Limited Edition Sneakers;Shearling Mules;Lambskin Ballet Flats;"
                     "Bespoke Oxfords;Ostrich Cowboy Boots;Crocodile Boots;Silk Evening Pumps;Pearl Heels;"
                     "Couture Wedge Heels;Designer Espadrilles;Calf Hair Loafers;Cashmere-Lined Boots;"
                     "Hand-Painted Leather Shoes;Mirror-Shine Patent Oxfords;Jeweled Sandals;Feather-Trim Mules;"
                     "Designer Rain Boots;Luxury Slide Sandals;Velvet Loafers;Monogram Sneakers;Glass Slipper Heels;"
                     "Designer Hiking Boots;Mesh Crystal Pumps;Designer Combat Boots;Luxury Shoe Valet Box;Horsehair Shoe Brush Set"),
    },
    "athletic": {
        "budget": ("gym basics", "Dry-Fit Tee;Gym Shorts;Compression Shorts;Basic Sports Bra;Cotton Leggings;Sweat Headband;"
                   "Wristbands;Athletic Socks 6-Pack;No-Show Socks;Track Jacket;Running Tank;Muscle Tank;Mesh Shorts;"
                   "Jump Rope;Water Bottle;Gym Bag;Shaker Bottle;Workout Gloves;Yoga Mat;Resistance Band Set;"
                   "Foam Roller;Sweat Towel;Training Tights;Cropped Hoodie;Fleece Joggers;Windbreaker;Running Hat;"
                   "Base Layer Top;Base Layer Pants;Racerback Tank;Bike Shorts;Skort;Volleyball Shorts;"
                   "Basketball Jersey;Softball Pants;Soccer Socks;Shin Guards;Mouth Guard;Knee Pads;Arm Sleeves"),
        "premium": ("running and studio", "Performance Running Shoes;Trail Running Shoes;Cross Training Shoes;High-Support Sports Bra;"
                    "Seamless Leggings;Running Jacket;Reflective Running Vest;Heart Rate Chest Strap;Running Belt;"
                    "Hydration Vest;Compression Socks;Studio Wrap;Barre Socks;Pilates Ring;Cork Yoga Block;Yoga Strap;"
                    "Premium Yoga Mat;Cycling Jersey;Padded Cycling Shorts;Cycling Shoes;Spin Class Shoes;"
                    "Swim Goggles;Swim Cap;Training Swimsuit;Triathlon Suit;Tennis Dress;Tennis Polo;Golf Skort;"
                    "Thermal Running Tights;Running Gloves;Ear Warmer Band;Quarter-Zip Running Top;Anti-Chafe Balm;"
                    "Massage Gun;Adjustable Dumbbells;Kettlebell;Weighted Vest;Ab Wheel;Pull-Up Bar;Battle Rope"),
        "designer": ("luxury athleisure", "Cashmere Track Suit;Designer Leggings;Luxury Yoga Set;Silk Sports Bra;"
                     "Designer Running Shoes;Leather Gym Bag;Designer Windbreaker;Merino Base Layer Set;Designer Ski Jacket;"
                     "Ski Bib Pants;Luxury Tennis Whites;Designer Golf Jacket;Leather Yoga Mat;Gold-Plated Kettlebell;"
                     "Designer Puffer Vest;Luxury Swimsuit;Designer Cap;Cashmere Hoodie;Silk Running Shorts;"
                     "Smart Fitness Ring;Designer Sweatband Set;Luxury Duffel;Designer Sneaker Boots;Couture Bodysuit;"
                     "Designer Bike Shorts Set;Leather Jump Rope;Walnut Rowing Machine;Designer Smart Bottle;"
                     "Luxury Recovery Robe;Designer Joggers;Cashmere Socks;Designer Visor;Luxury Ski Goggles;"
                     "Designer Gym Towel Set;Silk Headband;Designer Fleece;Luxury Base Layer Top;Designer Thermal Leggings;"
                     "Designer Pilates Set;Hand-Stitched Boxing Gloves"),
    },
    "outerwear": {
        "budget": ("everyday coats", "Rain Poncho;Packable Rain Jacket;Fleece Jacket;Hooded Windbreaker;Puffer Jacket;Puffer Vest;"
                   "Denim Jacket;Canvas Barn Coat;Sherpa Lined Hoodie;Quilted Jacket;Kids Puffer Coat;Snow Pants;"
                   "Knit Gloves;Winter Hat;Fleece Scarf;Ear Muffs;Clear Umbrella;Compact Umbrella;Rain Hat;"
                   "Insulated Work Coat;Bomber Jacket;Coach Jacket;Anorak;Softshell Jacket;Rain Pants;Shell Jacket;"
                   "Fleece Vest;Hand Warmers Pack;Neck Gaiter;Balaclava;Kids Raincoat;Kids Snow Bib;Waterproof Mittens;"
                   "Stadium Blanket Coat;Shacket;Utility Vest;Hunting Jacket;Camo Coat;Reflective Rain Coat;Thermal Gloves"),
        "premium": ("all-weather outfitters", "Down Parka;Waterproof Shell;Insulated Ski Jacket;Ski Pants;Wool Peacoat;Duffle Coat;"
                    "Waxed Jacket;Trench Coat;Wool Car Coat;Leather Gloves;Touchscreen Gloves;Cashmere-Blend Scarf;"
                    "Wool Fedora;Waterproof Hiking Jacket;Three-in-One Jacket;Heated Jacket;Heated Gloves;"
                    "Long Down Coat;Quilted Barn Jacket;Rain Trench;Storm Umbrella;Golf Umbrella;Waterproof Boots Covers;"
                    "Wool Cape;Shearling Collar Jacket;Suede Jacket;Fleece Lined Leggings;Thermal Union Suit;"
                    "Snowboard Jacket;Snowboard Pants;Ski Helmet;Ski Goggles;Ski Gloves;Ski Socks;Merino Neck Warmer;"
                    "Parka Liner;Wool Overcoat;Rain Cape;Faux Fur Coat;Insulated Overalls"),
        "designer": ("luxury coats", "Cashmere Coat;Vicuna Overcoat;Shearling Aviator Jacket;Mink-Trim Parka;Faux Fur Couture Coat;"
                     "Camel Hair Coat;Double-Face Wool Coat;Designer Down Jacket;Leather Trench;Suede Cape;"
                     "Silk-Lined Raincoat;Designer Ski Suit;Alpaca Wrap Coat;Cashmere Gloves;Lambskin Gloves;"
                     "Cashmere Beanie;Designer Umbrella;Couture Cape Coat;Designer Puffer;Quilted Leather Jacket;"
                     "Wool Opera Cape;Shearling Vest;Designer Rain Boots Set;Cashmere Snood;Fur-Lined Hood Parka;"
                     "Designer Gilet;Embroidered Wool Coat;Tweed Overcoat;Velvet Evening Coat;Designer Ski Goggles;"
                     "Cashmere Wrap;Designer Anorak;Belted Cashmere Coat;Hand-Tailored Topcoat;Silk Scarf Duo;"
                     "Mohair Coat;Cashmere Earmuffs;Designer Rain Trench;Leather Bomber;Shearling Trapper Hat"),
    },
    "sleepwear": {
        "budget": ("cozy basics", "Cotton Pajama Set;Flannel Pajama Pants;Sleep Shirt;Nightgown;Sleep Shorts;Lounge Tee;"
                   "Fleece Pajamas;Footed Onesie;Kids Pajama Set;Holiday Pajamas;Fuzzy Socks;Slipper Socks;Sleep Mask;"
                   "Thermal Sleep Set;Jersey Robe;Plush Robe;Waffle Robe;Lounge Joggers;Sweat Shorts;Night Shirt;"
                   "Boxer Shorts Pack;Briefs Pack;Cotton Panties Pack;Basic Bralette;Undershirts Pack;Camisole Pack;"
                   "Long Johns;Sleep Romper;Matching Couples Pajamas;Pet and Owner Pajamas;Hair Bonnet;Sleep Cap;"
                   "Cooling Pajamas;Maternity Pajamas;Nursing Nightgown;Lounge Hoodie;Fleece Shorts;Plush Slippers;"
                   "Boot Slippers;Lounge Leggings"),
        "premium": ("lounge and loungewear", "Modal Pajama Set;Bamboo Pajamas;Satin Pajama Set;Linen Pajamas;Cashmere-Blend Lounge Set;"
                    "Knit Lounge Set;Hooded Lounge Set;Spa Robe;Kimono Robe;Waffle Spa Set;Silk-Blend Nightgown;"
                    "Lace-Trim Chemise;Button Pajamas with Piping;Shawl Collar Robe;Lounge Wide-Leg Pants;"
                    "Ribbed Lounge Set;Wireless Bra;Seamless Underwear Set;Boxer Briefs Premium;Lounge Cardigan;"
                    "Sherpa Robe;Hooded Blanket;Wearable Blanket;Weighted Sleep Mask;Silk Pillow Sleep Mask;"
                    "Cooling Sleep Set;Moisture-Wicking Nightgown;Men's Robe;Men's Lounge Pants;Women's Sleep Tank;"
                    "Plaid Flannel Set;Fleece Lined Slippers;Leather Slippers;Lounge Sweatshirt;Velour Track Set;"
                    "Merino Sleep Socks;Silk Hair Wrap;Lounge Bodysuit;Travel Pajama Set;Robe and Slipper Gift Set"),
        "designer": ("silk and cashmere sleepwear", "Pure Silk Pajama Set;Silk Nightgown;Silk Robe with Lace;Cashmere Robe;"
                     "Cashmere Lounge Set;Hand-Embroidered Silk Set;Silk Camisole Set;Silk Sleep Mask;Silk Pillowcase Pair;"
                     "Velvet Robe;Monogrammed Silk Pajamas;Silk Boxers Set;Cashmere Socks;Cashmere Slippers;"
                     "Shearling Slippers;Designer Lounge Hoodie;Lace Peignoir Set;Silk Kimono;Silk Shorts Set;"
                     "Silk Night Shirt;Couture Bed Jacket;Cashmere Wrap;Silk Lounge Pants;Silk Bralette;"
                     "Embroidered Velvet Slippers;Silk Sleep Cap;Feather-Trim Robe;Cashmere Hooded Robe;"
                     "Satin Opera Robe;Silk Lounge Dress;Designer Pajama Gift Box;Lambskin Slippers;"
                     "Silk Hair Scrunchies Set;Hand-Smocked Nightgown;Silk Thermal Set;Cashmere Blanket Wrap;"
                     "Silk Travel Set;Mulberry Silk Romper;Designer Loungewear Set;Silk Eye Pillow"),
    },
    "accessories": {
        "budget": ("everyday bags and belts", "Canvas Tote;Drawstring Backpack;Crossbody Bag;Coin Purse;Card Wallet;Fanny Pack;"
                   "Reusable Shopping Bags;Lunch Bag;Basic Backpack;Belt Bag;Faux Leather Belt;Canvas Belt;"
                   "Baseball Cap;Bucket Hat;Knit Scarf;Hair Clips Pack;Scrunchies Pack;Headbands Pack;Bobby Pins;"
                   "Sunglasses;Reading Glasses;Keychain;Lanyard;Phone Wallet;Pencil Pouch;Cosmetic Bag;Travel Pouch;"
                   "Mesh Beach Bag;Clear Stadium Bag;Rain Hat;Gloves;Bandana Pack;Neck Scarf;Duffle Bag;Gym Tote;"
                   "Mini Backpack;Fabric Clutch;Wristlet;Suspenders;Luggage Tag"),
        "premium": ("leather goods", "Leather Tote;Leather Satchel;Leather Crossbody;Leather Wallet;Bifold Wallet;Money Clip;"
                    "Leather Belt;Reversible Belt;Leather Backpack;Briefcase;Laptop Bag;Messenger Bag;Weekender Bag;"
                    "Leather Card Case;Passport Holder;Travel Wallet;Leather Clutch;Evening Bag;Hobo Bag;Bucket Bag;"
                    "Saddle Bag;Leather Key Fob;Leather Gloves;Silk Scarf;Wool Fedora;Panama Hat;Leather Watch Strap;"
                    "Leather Phone Case;Tech Organizer;Carry-On Suitcase;Checked Suitcase;Garment Bag;Toiletry Kit;"
                    "Jewelry Travel Case;Umbrella;Leather Luggage Tags;Polarized Sunglasses;Pashmina;Cuff Links;Tie Bar"),
        "designer": ("luxury handbags", "Designer Quilted Handbag;Crocodile Handbag;Ostrich Tote;Python Clutch;Monogram Tote;"
                     "Designer Top-Handle Bag;Designer Shoulder Bag;Designer Belt Bag;Luxury Leather Belt;Designer Wallet;"
                     "Designer Card Holder;Luxury Luggage Set;Designer Backpack;Crystal Minaudiere;Beaded Evening Bag;"
                     "Designer Silk Scarf;Cashmere Shawl;Designer Sunglasses;Designer Hat;Luxury Briefcase;"
                     "Designer Weekender;Designer Bucket Bag;Mini Designer Bag;Luxury Phone Case;Designer Keyring;"
                     "Designer Passport Cover;Hand-Painted Handbag;Limited Edition Handbag;Designer Hobo;"
                     "Designer Saddle Bag;Exotic Leather Wallet;Designer Clutch;Gold-Hardware Belt;Designer Gloves;"
                     "Designer Umbrella;Designer Tie;Designer Pocket Square;Designer Cuff Links;Designer Hair Clip;"
                     "Luxury Trunk"),
    },
    "jewelry": {
        "budget": ("fashion jewelry", "Stud Earrings Set;Hoop Earrings;Dangle Earrings;Charm Bracelet;Bangle Set;Beaded Bracelet;"
                   "Friendship Bracelets;Chain Necklace;Pendant Necklace;Choker;Layered Necklace;Anklet;Toe Rings;"
                   "Stackable Rings;Mood Ring;Kids Jewelry Set;Hair Barrettes;Brooch;Lapel Pin;Ear Cuffs;"
                   "Clip-On Earrings;Sports Watch;Digital Watch;Kids Watch;Silicone Watch Band;Jewelry Box;"
                   "Ring Holder;Earring Organizer;Jewelry Cleaner;Locket;Initial Necklace;Birthstone Ring;"
                   "Stretch Bracelet;Pearl-Look Necklace;Crystal Studs;Cuff Bracelet;Body Chain;Nose Ring;"
                   "Belly Ring;Charm Pack"),
        "premium": ("gold and silver", "Sterling Silver Hoops;Sterling Bracelet;Sterling Pendant;14K Gold Studs;14K Gold Chain;"
                    "Gold Hoop Earrings;Gold Bangle;Gold Locket;Gold Cross Necklace;Silver Cross Necklace;"
                    "Freshwater Pearl Necklace;Pearl Earrings;Birthstone Pendant;Engraved Bar Necklace;"
                    "Name Necklace;Tennis Bracelet;Cubic Zirconia Ring;Men's Gold Chain;Men's Signet Ring;"
                    "Men's Wedding Band;Women's Wedding Band;Promise Ring;Class Ring;Charm Bracelet Gold;"
                    "Automatic Watch;Chronograph Watch;Dress Watch;Dive Watch;Smart Watch;Watch Winder;"
                    "Silver Cuff Links;Gold Tie Clip;Garnet Ring;Amethyst Earrings;Opal Pendant;Turquoise Ring;"
                    "Sapphire Studs;Ruby Pendant;Emerald Ring;Mother's Ring"),
        "designer": ("fine diamonds and luxury watches", "Diamond Solitaire Ring;Diamond Engagement Ring;Diamond Eternity Band;"
                     "Diamond Tennis Bracelet;Diamond Stud Earrings;Diamond Pendant;Diamond Riviere Necklace;"
                     "Platinum Wedding Band;Sapphire and Diamond Ring;Ruby and Diamond Earrings;Emerald Necklace;"
                     "South Sea Pearl Strand;Tahitian Pearl Earrings;Diamond Hoop Earrings;Yellow Diamond Ring;"
                     "Pink Diamond Pendant;Diamond Brooch;Diamond Tiara;Diamond Cuff;Swiss Luxury Watch;"
                     "Gold Luxury Watch;Diamond Bezel Watch;Tourbillon Watch;Platinum Watch;Vintage Estate Ring;"
                     "Art Deco Bracelet;Heirloom Cameo;Gold Cuff Links with Diamonds;Diamond Anniversary Band;"
                     "Diamond Initial Pendant;Diamond Drop Earrings;Gold Charm Necklace;Platinum Chain;"
                     "Custom Engagement Ring;Diamond Men's Ring;Jade Bangle;Tanzanite Ring;Alexandrite Ring;"
                     "Black Diamond Studs;Jewelry Safe"),
    },
    "beauty": {
        "budget": ("drugstore beauty", "Tinted Lip Balm;Lip Gloss;Mascara;Eyeliner Pencil;Brow Pencil;Pressed Powder;Liquid Foundation;"
                   "Concealer Stick;Blush Compact;Bronzer;Eyeshadow Quad;Makeup Sponge;Brush Set;Nail Polish;"
                   "Nail Polish Remover;Nail File Pack;Cotton Pads;Makeup Wipes;Face Wash;Moisturizer;Sunscreen SPF 30;"
                   "Lip Liner;Setting Spray;Primer;Highlighter Stick;False Lashes;Lash Glue;Tweezers;Eyelash Curler;"
                   "Pencil Sharpener;Face Masks Pack;Pimple Patches;Micellar Water;Toner;Lip Scrub;Color Corrector;"
                   "Tinted Moisturizer;Cream Blush;Kids Play Makeup;Makeup Bag"),
        "premium": ("prestige cosmetics", "Long-Wear Foundation;Serum Foundation;Full-Coverage Concealer;Liquid Highlighter;"
                    "Eyeshadow Palette;Matte Liquid Lipstick;Satin Lipstick;Lip Oil;Lengthening Mascara;Waterproof Mascara;"
                    "Liquid Eyeliner;Brow Gel;Brow Pomade;Setting Powder;Cream Bronzer;Contour Kit;Vitamin C Serum;"
                    "Hyaluronic Serum;Retinol Night Cream;Eye Cream;Clay Mask;Sheet Mask Set;Cleansing Balm;"
                    "Exfoliating Toner;Mineral Sunscreen;Face Oil;Jade Roller;Gua Sha Stone;LED Face Mask;"
                    "Professional Brush Set;Beauty Blender;Gel Nail Kit;Cuticle Oil;Lip Mask;Makeup Mirror with Light;"
                    "Travel Makeup Case;Magnetic Lashes;Brow Lamination Kit;Self-Tanner;Shimmer Body Oil"),
        "designer": ("luxury skin care and makeup", "Luxury Face Cream;Caviar Serum;Gold Leaf Mask;Luxury Eye Serum;"
                     "Couture Lipstick;Refillable Gold Lipstick;Luxury Foundation;Luxury Powder Compact;Luxury Eyeshadow Palette;"
                     "Luxury Mascara;Diamond Dust Highlighter;Luxury Blush;Rose Gold Face Roller;Luxury Cleansing Oil;"
                     "Platinum Night Cream;Luxury Lip Balm;Pearl Powder;Luxury Primer;Luxury Setting Mist;Luxury Brush Set;"
                     "Silk Makeup Pouch;Luxury Vanity Case;Luxury Nail Lacquer;Luxury Hand Cream;Luxury Neck Cream;"
                     "Luxury Body Serum;Microcurrent Device;Luxury Sheet Masks;Luxury Eye Patches;Luxury Lip Gloss;"
                     "Luxury Brow Kit;Luxury Self-Tanning Drops;Luxury Sunscreen;Luxury Exfoliant;Luxury Toner;"
                     "Luxury Facial Mist;Luxury Concealer;Luxury Makeup Remover;Luxury Skincare Fridge;Luxury Beauty Gift Set"),
    },
    "hair": {
        "budget": ("everyday hair care", "Shampoo;Conditioner;2-in-1 Shampoo;Kids Detangler;Hair Gel;Hair Spray;Mousse;Pomade;"
                   "Leave-In Conditioner;Dry Shampoo;Wide-Tooth Comb;Paddle Brush;Round Brush;Hair Ties Pack;"
                   "Claw Clips;Shower Cap;Satin Bonnet;Spray Bottle;Hair Oil;Edge Control;Curl Cream;Hair Dye Kit;"
                   "Root Touch-Up;Sectioning Clips;Rollers Set;Hair Pins;Basic Blow Dryer;Basic Flat Iron;"
                   "Basic Curling Iron;Clippers;Beard Trimmer;Beard Oil;Lice Comb;Dandruff Shampoo;Hair Mask;"
                   "Heat Protectant;Hair Wax;Headband;Bun Maker;Braid Spray"),
        "premium": ("salon professional", "Salon Shampoo;Salon Conditioner;Bond Repair Treatment;Keratin Treatment;Color-Safe Shampoo;"
                    "Purple Shampoo;Scalp Scrub;Scalp Serum;Argan Oil;Curl Defining Gel;Volumizing Spray;Texture Spray;"
                    "Ionic Blow Dryer;Ceramic Flat Iron;Titanium Flat Iron;Hot Air Brush;Curling Wand;Hot Rollers;"
                    "Diffuser Attachment;Professional Shears;Thinning Shears;Cape;Salon Chair Cushion;Boar Bristle Brush;"
                    "Detangling Brush;Silk Scrunchies;Clip-In Extensions;Ponytail Extension;Synthetic Wig;Wig Stand;"
                    "Wig Cap;Lace Glue;Hair Steamer;Deep Conditioner;Protein Treatment;Hair Gloss;Toner;"
                    "Professional Clippers;Straight Razor;Barber Kit"),
        "designer": ("luxury salon", "Luxury Hair Dryer;Luxury Air Styler;Luxury Flat Iron;Gold Plated Curling Wand;Human Hair Wig;"
                     "Lace Front Wig;Human Hair Extensions;Luxury Shampoo;Luxury Conditioner;Caviar Hair Mask;"
                     "Luxury Hair Oil;Luxury Hair Perfume;Silk Hair Wrap;Luxury Paddle Brush;Tortoiseshell Comb;"
                     "Luxury Scalp Treatment;Luxury Dry Shampoo;Luxury Styling Cream;Luxury Hair Serum;Crystal Hair Pins;"
                     "Pearl Hair Clip;Velvet Headband;Luxury Barrette;Luxury Bond Treatment;Luxury Curl Cream;"
                     "Luxury Shine Spray;Luxury Root Spray;Luxury Gloss Treatment;Luxury Beard Kit;Silver Shaving Set;"
                     "Badger Shaving Brush;Luxury Shaving Cream;Luxury Aftershave Balm;Luxury Hair Mist;"
                     "Luxury Travel Dryer;Luxury Wig Care Kit;Luxury Hair Towel;Luxury Detangling Spray;"
                     "Luxury Hair Gift Set;Luxury Salon Robe"),
    },
    "bath": {
        "budget": ("bath basics", "Bar Soap Pack;Body Wash;Hand Soap;Hand Sanitizer;Bubble Bath;Kids Body Wash;Loofah;Bath Sponge;"
                   "Body Lotion;Cocoa Butter;Petroleum Jelly;Deodorant;Antiperspirant;Body Spray;Epsom Salt;"
                   "Washcloth Set;Shower Caddy;Bath Mat;Shower Curtain;Toothbrush Pack;Toothpaste;Mouthwash;Floss;"
                   "Razors Pack;Shaving Gel;Cotton Swabs;Bath Toys;Foot Cream;Lip Balm;Hand Cream;Body Powder;"
                   "Shower Steamers;Bath Crayons;Kids Toothbrush;Travel Size Kit;Soap Dish;Toilet Paper Bulk;"
                   "Tissues;Air Freshener;Night Light"),
        "premium": ("spa at home", "Bath Bomb Set;Bath Salts;Bath Oil;Body Scrub;Body Butter;Shea Butter;Aromatherapy Shower Steamers;"
                    "Essential Oil Set;Diffuser;Bamboo Bath Caddy;Bath Pillow;Turkish Towels;Waffle Towels;Plush Bath Robe;"
                    "Spa Headband;Foot Soak;Pumice Stone;Dry Brush;Konjac Sponge;Electric Toothbrush;Water Flosser;"
                    "Rainfall Shower Head;Filtered Shower Head;Heated Towel Rack;Teak Shower Stool;Candle Set;"
                    "Soy Candle;Bath Tray;Body Oil;Natural Deodorant;Charcoal Soap;Goat Milk Soap;Oatmeal Bath;"
                    "Hand Wash and Lotion Set;Foot Mask;Hand Mask;Massage Oil;Hair Towel Wrap;Shower Speaker;Spa Gift Basket"),
        "designer": ("luxury spa", "Luxury Bath Soak;Rose Petal Bath;Gold Flake Body Oil;Luxury Body Cream;Luxury Hand Wash;"
                     "Luxury Hand Balm;Marble Soap Dish;Crystal Diffuser;Luxury Scented Candle;Cashmere Robe;"
                     "Egyptian Cotton Towels;Luxury Bath Mat;Luxury Body Scrub;Luxury Shower Gel;Luxury Bath Oil;"
                     "Luxury Foot Cream;Luxury Deodorant;Silver Toothbrush Holder;Luxury Toothpaste;Luxury Mouth Rinse;"
                     "Luxury Shaving Set;Luxury Bath Salts;Pink Himalayan Salt Stone;Heated Massage Stones;"
                     "Luxury Soap Bars;Luxury Room Spray;Luxury Reed Diffuser;Luxury Bath Tray;Luxury Bath Pillow;"
                     "Luxury Body Mist;Luxury Lip Treatment;Luxury Body Lotion;Luxury Sponge;Luxury Slippers;"
                     "Luxury Spa Headband;Luxury Bath Gift Box;Luxury Vanity Mirror;Luxury Shower Head;"
                     "Luxury Towel Warmer;Luxury Aromatherapy Set"),
    },
    "fragrance": {
        "budget": ("body sprays and dupes", "Body Mist Vanilla;Body Mist Coconut;Body Mist Berry;Body Mist Cucumber Melon;Body Spray Men;"
                   "Cologne Spray Classic;Fresh Scent Deodorant Spray;Roll-On Perfume;Solid Perfume;Kids Body Spray;"
                   "Travel Perfume Atomizer;Scented Lotion;Shimmer Body Mist;Hair Mist;Aftershave Splash;Cologne Sampler;"
                   "Perfume Sampler;Musk Oil;Vanilla Oil;Sandalwood Oil;Rose Water Spray;Lavender Pillow Mist;"
                   "Linen Spray;Car Scent;Scented Sachets;Mini Perfume Set;Fruity Eau de Toilette;Floral Eau de Toilette;"
                   "Citrus Cologne;Sport Cologne;Fresh Aquatic Spray;Cherry Blossom Mist;Honeysuckle Mist;"
                   "Sweet Pea Mist;Amber Body Spray;Peony Spray;Gardenia Spray;Jasmine Roll-On;Patchouli Oil;"
                   "Gift Set Body Spray Trio"),
        "premium": ("department store fragrance", "Eau de Parfum Floral;Eau de Parfum Gourmand;Eau de Parfum Oriental;Eau de Toilette Fresh;"
                    "Men's Eau de Toilette Woody;Men's Cologne Aquatic;Men's Cologne Spicy;Unisex Citrus Cologne;"
                    "Rose Eau de Parfum;Vanilla Eau de Parfum;Lavender Eau de Parfum;Sandalwood Cologne;Leather Cologne;"
                    "Vetiver Cologne;Tobacco Vanilla Cologne;Coconut Eau de Parfum;Fig Eau de Parfum;Pear Eau de Parfum;"
                    "White Tea Eau de Parfum;Green Tea Cologne;Neroli Cologne;Bergamot Cologne;Cedar Cologne;Musk Parfum;"
                    "Amber Parfum;Iris Parfum;Tuberose Parfum;Lily of the Valley Parfum;Orange Blossom Parfum;"
                    "Perfume Gift Set;Cologne Gift Set;Travel Spray Trio;Discovery Sample Set;Body Lotion Pair;"
                    "Shower Gel Pair;Aftershave Balm;Perfume Refill;Perfume Rollerball;Scented Candle Pair;Perfume Tray"),
        "designer": ("haute parfumerie", "Oud Extrait;Rose Oud Parfum;Royal Amber Extrait;Saffron Parfum;Ambergris Extrait;"
                     "Bespoke Perfume Blend;Crystal Flacon Parfum;Limited Edition Parfum;Orris Butter Extrait;"
                     "Jasmine Sambac Extrait;Bulgarian Rose Extrait;Indian Sandalwood Extrait;Leather Oud Cologne;"
                     "Vintage Reissue Parfum;Perfume Oil in Gold Bottle;Haute Couture Cologne;Imperial Cologne;"
                     "Private Collection Parfum;Black Truffle Parfum;Champagne Parfum;Cashmere Wood Extrait;"
                     "Golden Tuberose Extrait;White Oud Parfum;Velvet Rose Extrait;Incense Parfum;Vanilla Absolute;"
                     "Perfume Organ Set;Crystal Atomizer;Silver Perfume Tray;Leather Travel Case for Perfume;"
                     "Parfum Discovery Box;Luxury Scented Candle Trio;Luxury Home Fragrance;Engraved Perfume Bottle;"
                     "Parfum Hair Mist;Parfum Body Cream;Parfum Soap Set;Perfume Pendant;Fragrance Wardrobe Box;"
                     "Masterclass Scent Session"),
    },
    "furniture": {
        "budget": ("flat-pack furniture", "Folding Chair;Folding Table;Futon;Bean Bag Chair;Bookshelf 3-Shelf;Cube Organizer;Nightstand;"
                   "Dresser 4-Drawer;TV Stand;Coffee Table;Side Table;Desk;Office Chair;Bar Stools Pair;Kitchen Table;"
                   "Dining Chairs Pair;Shoe Rack;Coat Rack;Storage Bench;Loft Bed;Bunk Bed;Twin Bed Frame;Daybed;"
                   "Kids Table and Chairs;Toy Chest;Floor Lamp Table;Ladder Shelf;Corner Shelf;Rolling Cart;"
                   "Plastic Drawers;Patio Chair;Patio Table;Camp Chair;Gaming Chair;Lap Desk;Folding Bed;Room Divider;"
                   "Over-Toilet Shelf;Entryway Table;Mattress in a Box"),
        "premium": ("solid wood and comfort", "Sectional Sofa;Leather Sofa;Loveseat;Recliner;Power Recliner;Lift Chair;Accent Chair;"
                    "Rocking Chair;Glider;Ottoman;Solid Oak Dining Table;Extendable Table;Upholstered Dining Chairs;"
                    "China Cabinet;Buffet Sideboard;Queen Bed Frame;King Bed Frame;Platform Bed;Sleigh Bed;Canopy Bed;"
                    "Tall Dresser;Chest of Drawers;Armoire;Vanity with Mirror;Entertainment Center;Bookcase with Doors;"
                    "Roll-Top Desk;Standing Desk;Executive Chair;Filing Cabinet;Patio Dining Set;Outdoor Sofa;"
                    "Adirondack Chairs;Porch Swing;Hall Tree;Console Table;Hybrid Mattress;Memory Foam Mattress;"
                    "Adjustable Base;Kitchen Island"),
        "designer": ("designer interiors", "Italian Leather Sofa;Velvet Chesterfield;Designer Lounge Chair;Hand-Carved Four-Poster Bed;"
                     "Marble Dining Table;Walnut Live-Edge Table;Designer Dining Chairs;Crystal Console;Gilded Mirror;"
                     "Antique Armoire;Louis XV Chair;Chaise Lounge;Tufted Headboard;Designer Bar Cart;Brass Etagere;"
                     "Lacquered Sideboard;Inlaid Coffee Table;Hand-Painted Chest;Burl Wood Desk;Leather Desk Chair;"
                     "Designer Bench;Swivel Velvet Chair;Designer Ottoman;Teak Outdoor Set;Designer Daybed;"
                     "Luxury Mattress;Custom Library Shelves;Glass Display Cabinet;Designer Bookcase;Grand Piano Bench;"
                     "Designer Rocking Chair;Silk Upholstered Sofa;Designer Sectional;Designer Recliner;"
                     "Designer Bar Stools;Antique Writing Desk;Designer Nightstands Pair;Marble Side Table;"
                     "Designer Vanity;Designer Wine Cabinet"),
    },
    "bedding": {
        "budget": ("everyday bedding", "Microfiber Sheet Set;Pillowcase Pair;Bed Pillow;Body Pillow;Fleece Blanket;Throw Blanket;"
                   "Comforter Set;Bed in a Bag;Mattress Pad;Waterproof Mattress Protector;Pillow Protector;Kids Bedding Set;"
                   "Crib Sheets;Duvet Cover;Quilt;Bed Skirt;Fitted Sheet;Flat Sheet;Sleeping Bag;Air Mattress;"
                   "Futon Cover;Sofa Throw;Electric Blanket;Heated Mattress Pad;Weighted Blanket;Foam Topper;"
                   "Cooling Pillow;Wedge Pillow;Reading Pillow;Travel Pillow;Blackout Curtains;Curtain Rod;"
                   "Bath Towel Set;Kitchen Towels;Table Cloth;Placemats;Laundry Hamper;Under-Bed Storage;"
                   "Blanket Storage Bag;Lint Roller"),
        "premium": ("fine linens", "Percale Sheet Set;Sateen Sheet Set;Flannel Sheet Set;Bamboo Sheet Set;Linen Sheet Set;"
                    "Down Comforter;Down Alternative Comforter;Feather Pillow;Memory Foam Pillow;Latex Pillow;"
                    "Matelasse Coverlet;Quilted Coverlet;Euro Shams;Decorative Pillows;Chunky Knit Throw;Wool Blanket;"
                    "Cashmere-Blend Throw;Duvet Insert;Featherbed Topper;Latex Topper;Wool Mattress Pad;Silk Pillowcase;"
                    "Linen Duvet Cover;Velvet Quilt;Bed Runner;Sheer Curtains;Linen Curtains;Thermal Curtains;"
                    "Hotel Towel Set;Bath Sheet;Linen Napkins;Table Runner;Linen Tablecloth;Cotton Bath Rug;"
                    "Cedar Blanket Chest;Pillow Spray;Mattress Encasement;Kids Sleeping Bag;Weighted Throw;Heated Throw"),
        "designer": ("heirloom luxury linens", "Egyptian Cotton Sheet Set;Italian Linen Sheets;Mulberry Silk Sheets;Goose Down Duvet;"
                     "Eiderdown Comforter;Hungarian Goose Pillow;Cashmere Throw;Alpaca Blanket;Hand-Embroidered Duvet;"
                     "Monogrammed Sheet Set;Silk Duvet Cover;Velvet Bedspread;Lace Pillow Shams;Hand-Quilted Heirloom Quilt;"
                     "Jacquard Coverlet;Silk Throw Pillows;Fur Throw;Luxury Mattress Topper;Designer Bed Scarf;"
                     "Hotel Collection Towels;Turkish Cotton Bath Sheets;Linen Hand Towels;Embroidered Tablecloth;"
                     "Damask Napkins;Silk Curtains;Velvet Drapes;Custom Drapery;Luxury Bath Rug;Cashmere Bed Socks;"
                     "Silk Eye Mask Set;Designer Pillow Inserts;Luxury Crib Bedding;Sateen Euro Shams;"
                     "Luxury Down Topper;Wool Duvet;Hand-Woven Blanket;Designer Table Linens;Luxury Linen Spray;"
                     "Luxury Laundry Kit;Luxury Bedding Gift Set"),
    },
    "kitchen": {
        "budget": ("kitchen basics", "Nonstick Frying Pan;Saucepan;Stock Pot;Baking Sheet;Muffin Tin;Cake Pan;Loaf Pan;Mixing Bowls;"
                   "Measuring Cups;Measuring Spoons;Spatula Set;Wooden Spoons;Whisk;Can Opener;Vegetable Peeler;"
                   "Cutting Board;Paring Knife;Chef's Knife Basic;Kitchen Shears;Colander;Strainer;Grater;Ladle;"
                   "Tongs;Pot Holders;Oven Mitts;Dish Towels;Dish Rack;Food Storage Containers;Plastic Cups;"
                   "Melamine Plates;Flatware Set;Mugs Set;Drinking Glasses;Ice Cube Trays;Pizza Cutter;Rolling Pin;"
                   "Timer;Salt and Pepper Shakers;Paper Towel Holder"),
        "premium": ("cook's kitchen", "Stainless Cookware Set;Cast Iron Skillet;Dutch Oven;Wok;Grill Pan;Roasting Pan;Sheet Pan Set;"
                    "Chef's Knife;Santoku Knife;Bread Knife;Knife Block Set;Honing Steel;Whetstone;Mandoline;"
                    "Stand Mixer;Hand Mixer;Food Processor;Blender;Immersion Blender;Air Fryer;Slow Cooker;Pressure Cooker;"
                    "Rice Cooker;Waffle Maker;Electric Kettle;Pour-Over Coffee Set;French Press;Espresso Machine;"
                    "Coffee Grinder;Toaster Oven;Stoneware Dinnerware;Glass Storage Set;Spice Rack;Herb Keeper;"
                    "Pasta Maker;Pizza Stone;Meat Thermometer with Voice;Kitchen Scale with Voice;Silicone Baking Mats;"
                    "Apron"),
        "designer": ("chef's luxury", "Copper Cookware Set;Hand-Forged Japanese Knife;Damascus Steel Knife Set;Enameled Cast Iron Set;"
                     "Copper Sauce Pan;Copper Mixing Bowl;Professional Stand Mixer;Italian Espresso Machine;"
                     "Commercial Blender;Sous Vide Circulator;Smoking Gun;Marble Pastry Board;Olive Wood Board;"
                     "Fine Bone China Set;Crystal Wine Glasses;Crystal Decanter;Sterling Flatware;Gold Flatware;"
                     "Silver Serving Set;Porcelain Teapot;Tea Service;Cake Stand;Copper Kettle;Hand-Thrown Pottery Set;"
                     "Truffle Slicer;Caviar Server;Cheese Knife Set;Linen Chef's Apron;Pasta Extruder;Gelato Maker;"
                     "Bread Proofing Basket;Pizza Oven;Vacuum Sealer;Pro Torch;Copper Measuring Cups;Wine Aerator;"
                     "Champagne Saber;Oyster Knife Set;Gold-Rim Dinner Plates;Chef's Table Cookbook"),
    },
    "decor": {
        "budget": ("simple decor", "Picture Frame;Collage Frame;Wall Clock;Faux Plant;Faux Flowers;Vase;Candle Holder;Tea Lights;"
                   "Throw Pillow;Pillow Cover;Wall Hooks;Floating Shelf;Mirror;Door Mirror;Area Rug;Door Mat;"
                   "Curtain Panels;Wall Decals;String Lights;Fairy Lights Jar;Basket;Storage Bin;Doorstop;"
                   "Decorative Tray;Coasters;Bookends;Magnets;Photo Album;Bulletin Board;Chalkboard Sign;Welcome Sign;"
                   "Wreath;Seasonal Garland;Scented Candle;Wax Melts;Wax Warmer;Room Spray;Window Film;Shower Curtain Art;"
                   "Kids Wall Art"),
        "premium": ("farmhouse and cottage", "Shiplap Wall Shelf;Farmhouse Clock;Galvanized Planter;Mason Jar Vases;"
                    "Wooden Lantern;Wire Basket;Woven Wall Basket;Rattan Mirror;Jute Rug;Wool Rug;Braided Rug;"
                    "Quilted Throw;Embroidered Pillow;Ceramic Pitcher;Stoneware Crock;Wooden Dough Bowl;Candle Lantern;"
                    "Pressed Flower Art;Canvas Print;Framed Botanical Prints;Barn Door Hardware;Window Shutters;"
                    "Plate Wall Set;Hanging Planter;Terrarium;Live Succulent Set;Brass Candlesticks;Glass Cloche;"
                    "Hurricane Vase;Reed Diffuser;Linen Pillow;Cottage Bench Cushion;Mantel Clock;Wall Sconce Candle;"
                    "Decorative Ladder;Vintage-Style Sign;Weather Station;Wind Chime;Garden Flag;Porch Lantern"),
        "designer": ("gallery and fine art", "Original Oil Painting;Limited Edition Print;Bronze Sculpture;Marble Bust;"
                     "Crystal Vase;Murano Glass Bowl;Venetian Mirror;Gilded Frame;Antique Clock;Silk Rug;Persian Rug;"
                     "Hand-Knotted Rug;Tapestry;Porcelain Figurine;Chinoiserie Vase;Silver Candelabra;Crystal Candlesticks;"
                     "Designer Throw Pillow;Velvet Pillow;Fur Pillow;Signed Photograph;Art Deco Lamp Base;Gilded Tray;"
                     "Onyx Bookends;Lacquer Box;Hand-Blown Glass Ornament;Designer Candle;Luxury Diffuser;"
                     "Grandfather Clock;Decorative Globe;Antique Map;Marble Obelisk;Crystal Sculpture;Jade Carving;"
                     "Designer Wall Mirror;Custom Portrait;Ceramic Art Vase;Gold Leaf Wall Art;Designer Coffee Table Book;"
                     "Museum Replica Statue"),
    },
    "lighting": {
        "budget": ("bulbs and basics", "LED Bulb Pack;Soft White Bulbs;Daylight Bulbs;Night Light;Plug-In Motion Light;Desk Lamp;"
                   "Clip Lamp;Floor Lamp;Table Lamp;Lamp Shade;Book Light;Flashlight;Lantern;Headlamp;Battery Pack;"
                   "Under-Cabinet Light Strip;Closet Light;Puck Lights;Solar Path Lights;String Lights;Rope Lights;"
                   "Extension Cord;Power Strip;Timer Plug;Lamp Harp;Bulb Changer Pole;Candle Bulbs;Appliance Bulb;"
                   "Black Light;Party Light;Kids Night Light;Glow Sticks;LED Candles;Emergency Light;Porch Light Bulb;"
                   "Motion Sensor Bulb;Reading Lamp;Torchiere Lamp;Tap Light;Battery Candles"),
        "premium": ("smart and decorative lighting", "Smart Bulb Pack;Smart Light Strip;Smart Plug;Voice-Controlled Lamp;Dimmer Switch;"
                    "Pendant Light;Island Pendant Set;Flush Mount Light;Semi-Flush Mount;Ceiling Fan with Light;"
                    "Track Lighting;Recessed Lights Kit;Wall Sconce;Vanity Light Bar;Arc Floor Lamp;Tripod Lamp;"
                    "Ceramic Table Lamp;Glass Table Lamp;Touch Lamp;Swing Arm Lamp;Picture Light;Bedside Reading Light;"
                    "Outdoor Wall Lantern;Landscape Spotlight;Motion Floodlight;Solar Floodlight;Lamp Post Light;"
                    "Edison Bulbs;Filament String Lights;Salt Lamp;Lava Lamp;Sunrise Alarm Light;Daylight Therapy Lamp;"
                    "Magnifier Lamp;Cabinet Lights Set;Stair Lights;Deck Lights;Paper Lantern;Rattan Pendant;Linen Shade"),
        "designer": ("chandeliers and statement lights", "Crystal Chandelier;Murano Glass Chandelier;Wrought Iron Chandelier;"
                     "Brass Sputnik Chandelier;Tiffany Lamp;Art Deco Sconce;Alabaster Pendant;Crystal Wall Sconce;"
                     "Designer Floor Lamp;Marble Table Lamp;Gold Leaf Lamp;Hand-Blown Glass Pendant;Bubble Chandelier;"
                     "Beaded Chandelier;Antique Gas Lamp;Bronze Lantern;Venetian Lantern;Designer Arc Lamp;"
                     "Mid-Century Lamp;Brass Banker's Lamp;Silk Lamp Shade;Crystal Candelabra Lamp;Designer Picture Light;"
                     "Designer Pendant Trio;Porcelain Lamp;Onyx Lamp;Designer Ceiling Medallion;Cascading Crystal Light;"
                     "Smart Chandelier;Designer Sconce Pair;Hand-Forged Lantern;Stained Glass Lamp;Designer Desk Lamp;"
                     "Silver Table Lamp;Mother-of-Pearl Lamp;Designer Outdoor Lantern;Grand Foyer Chandelier;"
                     "Designer Lamp Finial Set;Designer Light Sculpture;Antique Oil Lamp"),
    },
    "appliances": {
        "budget": ("small appliances", "Two-Slice Toaster;Drip Coffee Maker;Single-Serve Coffee Maker;Microwave Compact;Hot Plate;"
                   "Electric Griddle;Sandwich Maker;Hot Dog Roller;Popcorn Maker;Mini Fridge;Box Fan;Tower Fan;"
                   "Space Heater;Steam Iron;Garment Steamer;Hand Vacuum;Stick Vacuum;Basic Upright Vacuum;Mini Blender;"
                   "Can Opener Electric;Egg Cooker;Mini Food Chopper;Electric Skillet;Hand Blender;Crock Pot Small;"
                   "Personal Humidifier;Dehumidifier Small;Window AC Unit;Portable Washer;Dryer Rack Electric;"
                   "Countertop Ice Maker;Water Dispenser;Tea Kettle Electric;Waffle Maker Mini;Quesadilla Maker;"
                   "Lint Shaver;Bag Sealer;Heating Pad;Hair Dryer;Alarm Clock with Voice"),
        "premium": ("home appliances", "Refrigerator;French Door Refrigerator;Chest Freezer;Upright Freezer;Electric Range;Gas Range;"
                    "Wall Oven;Cooktop;Over-Range Microwave;Dishwasher;Front Load Washer;Top Load Washer;Electric Dryer;"
                    "Gas Dryer;Washer Dryer Combo;Robot Vacuum;Cordless Vacuum;Carpet Cleaner;Steam Mop;Air Purifier;"
                    "Whole-Home Humidifier;Dehumidifier;Portable Air Conditioner;Mini Split AC;Water Heater;"
                    "Water Softener;Garbage Disposal;Range Hood;Trash Compactor;Wine Fridge;Beverage Cooler;Ice Maker;"
                    "Talking Microwave;Talking Washer;Smart Thermostat;Sewing Machine;Serger;Pressure Washer;"
                    "Generator;Floor Polisher"),
        "designer": ("luxury appliances", "Pro-Style Range;Built-In Refrigerator;Column Freezer;Steam Oven;Speed Oven;Warming Drawer;"
                     "Induction Cooktop;Designer Range Hood;Panel-Ready Dishwasher;Built-In Coffee System;"
                     "Built-In Wine Column;Clear Ice Maker;Outdoor Kitchen Grill;Outdoor Refrigerator;Pizza Oven Built-In;"
                     "Smart Laundry Pair;Steam Closet;Luxury Robot Vacuum;Designer Air Purifier;Designer Fan;"
                     "Designer Heater;Retro Refrigerator;Retro Range;Copper Range;Luxury Microwave Drawer;"
                     "Luxury Trash Compactor;Built-In Teppanyaki Grill;Luxury Wine Cellar Unit;Luxury Ice Machine;"
                     "Luxury Beer Tap;Designer Toaster;Designer Kettle;Designer Stand Fan;Smart Kitchen Display;"
                     "Luxury Water Filter;Luxury Garment Care System;Luxury Bread Maker;Luxury Juicer;"
                     "Luxury Sous Vide Oven;Luxury Coffee Roaster"),
    },
    "electronics": {
        "budget": ("cables and gadgets", "USB-C Cable;Lightning Cable;Wall Charger;Car Charger;Power Bank;HDMI Cable;Ethernet Cable;"
                   "Surge Protector;Batteries AA;Batteries AAA;Wired Earbuds;Computer Mouse;Keyboard;Mouse Pad;"
                   "USB Flash Drive;Memory Card;Webcam;Laptop Stand;Cooling Pad;Screen Cleaner;Cable Organizer;"
                   "USB Hub;Card Reader;Universal Remote;TV Wall Mount;Antenna;Basic Calculator;Talking Calculator;"
                   "Digital Clock;Radio;Portable CD Player;Walkie Talkies;Kids Tablet;Basic Laptop;Chromebook;"
                   "Desk Fan USB;Phone Stand;Selfie Stick;Ring Light;Smart Plug"),
        "premium": ("computers and home tech", "Gaming Laptop;Ultrabook;Desktop Computer;All-in-One Computer;4K Monitor;Curved Monitor;"
                    "Mechanical Keyboard;Ergonomic Mouse;External Hard Drive;Solid State Drive;Wi-Fi Router;Mesh Wi-Fi System;"
                    "Network Storage;Laser Printer;Photo Printer;Document Scanner;Braille Display;Screen Reader Keyboard;"
                    "4K Smart TV;OLED TV;Streaming Stick;Blu-ray Player;Home Projector;Projector Screen;Smart Speaker;"
                    "Smart Display;Video Doorbell;Security Camera;Smart Lock;Drone;Action Camera;Mirrorless Camera;"
                    "Camera Lens;Tripod;E-Reader;Graphics Tablet;VR Headset;3D Printer;Label Maker;UPS Battery Backup"),
        "designer": ("high-end technology", "Flagship Workstation;Professional Laptop;8K TV;Laser TV;Home Theater Projector;"
                     "Studio Display;Designer Smart Speaker;Luxury Turntable;Premium Camera;Medium Format Camera;"
                     "Cinema Camera;Luxury Drone;Gold Edition Laptop;Hand-Built Keyboard;Designer Mouse;"
                     "Luxury Smart Home Hub;Whole-Home Automation Kit;Luxury Security System;Designer Router;"
                     "Luxury VR Headset;Holographic Display;Smart Mirror;Luxury E-Reader;Designer Charging Station;"
                     "Luxury Power Bank;Leather Laptop Sleeve;Designer Phone Stand;Luxury Projector Lift;"
                     "Luxury Media Server;Luxury Gaming PC;Custom Water-Cooled PC;Luxury Monitor Arm;"
                     "Designer Desk Pad;Luxury Smart Glasses;Premium Braille Notetaker;Luxury Webcam;Designer Tablet Case;"
                     "Luxury Smart Pen;Luxury Robot Companion;Luxury Telescope"),
    },
    "phones": {
        "budget": ("prepaid phones and cases", "Prepaid Phone;Flip Phone;Senior Big-Button Phone;Basic Smartphone;Kids Smartwatch;"
                   "Phone Case Clear;Phone Case Rugged;Screen Protector;Camera Lens Protector;Phone Grip;Phone Lanyard;"
                   "Phone Wallet Case;Car Phone Mount;Bike Phone Mount;Waterproof Phone Pouch;Charging Cable;"
                   "Charging Brick;Wireless Charging Pad;Car Charger Dual;Mini Power Bank;Wired Earbuds;"
                   "Budget Wireless Earbuds;Bluetooth Speaker Mini;Selfie Light;Phone Tripod;Stylus Pen;Tablet Case;"
                   "Budget Tablet;Kids Tablet Case;SIM Card Kit;Prepaid Card;Phone Cleaning Kit;Pop Socket;"
                   "Phone Armband;Neck Phone Holder;Bed Phone Holder;Phone Ring Light;Anti-Spy Screen Protector;"
                   "Charging Dock;Cable Protectors"),
        "premium": ("flagship phones", "Flagship Smartphone;Large Screen Smartphone;Foldable Phone;Flip Foldable Phone;Pro Tablet;"
                    "Tablet Keyboard Case;Tablet Pencil;Smartwatch;Fitness Tracker;Noise Canceling Earbuds;"
                    "Over-Ear Headphones;MagSafe Wallet;MagSafe Charger;3-in-1 Charging Stand;Leather Phone Case;"
                    "Rugged Tablet Case;Car Play Adapter;Bluetooth Tracker Tags;GPS Pet Tracker;Hotspot Device;"
                    "Hearing Aid Streamer;Bone Conduction Headphones;Phone Gimbal;Phone Camera Lenses;Phone Microphone;"
                    "Portable Phone Printer;Smart Ring;Smartwatch Bands;Tablet Stand;E-Ink Tablet;Phone Sanitizer;"
                    "Fast Charger;Travel Adapter;Satellite Messenger;Kids Smartphone;Senior Smartphone;"
                    "Accessible Smartphone with Voice;Braille Phone Case;Talking Caller ID;Waterproof Speaker"),
        "designer": ("luxury mobile", "Luxury Leather Phone;Gold Edition Smartphone;Titanium Smartphone;Luxury Foldable;"
                     "Diamond-Set Phone Case;Alligator Phone Case;Luxury Tablet;Luxury Smartwatch;Gold Smartwatch;"
                     "Ceramic Smartwatch;Luxury Earbuds;Designer Headphones;Luxury Charging Tray;Sterling Phone Stand;"
                     "Designer Phone Strap;Luxury Tablet Folio;Designer Watch Band;Luxury Smart Ring;Luxury Power Bank;"
                     "Luxury Car Mount;Luxury Travel Charger;Designer Cable Set;Engraved Phone Back;Luxury Stylus;"
                     "Designer Earbud Case;Luxury Phone Pouch;Concierge Phone Service;Luxury Satellite Phone;"
                     "Designer Speaker;Luxury Screen Protector;Luxury Phone Cleaning Kit;Designer Phone Wallet;"
                     "Luxury Smart Glasses;Luxury Tracker Tag;Luxury Watch Charger;Designer Wireless Pad;"
                     "Luxury Phone Holster;Luxury Phone Ring;Designer Tablet Sleeve;Luxury Phone Gift Box"),
    },
    "audio": {
        "budget": ("everyday audio", "Wired Headphones;Kids Headphones;Clock Radio;Shower Radio;Weather Radio;Crank Radio;"
                   "Bluetooth Speaker;Portable Boombox;CD Player;Cassette Player;Karaoke Microphone;Kids Karaoke Machine;"
                   "Aux Cable;Headphone Splitter;Headphone Adapter;Speaker Wire;RCA Cables;Bluetooth Receiver;"
                   "Bluetooth Transmitter;FM Transmitter;Earbud Tips;Headphone Case;Headphone Stand;Recorder Flute;"
                   "Harmonica;Ukulele Starter;Kazoo Pack;Tambourine;Shaker Eggs;Guitar Picks;Guitar Strings;Capo;"
                   "Clip-On Tuner;Metronome;Music Stand;Blank CDs;Voice Recorder;Talking Voice Recorder;Sleep Headband;"
                   "Gaming Headset"),
        "premium": ("musicians and home audio", "Acoustic Guitar;Electric Guitar;Bass Guitar;Guitar Amplifier;Digital Piano;"
                    "Keyboard 61-Key;Drum Kit;Electronic Drum Kit;Violin;Cello;Flute;Clarinet;Trumpet;Saxophone;"
                    "Banjo;Mandolin;Audio Interface;Studio Microphone;USB Microphone;Studio Monitors;Mixing Console;"
                    "DJ Controller;Studio Headphones;MIDI Controller;Effects Pedal;Looper Pedal;Turntable;Soundbar;"
                    "Subwoofer;AV Receiver;Bookshelf Speakers;Tower Speakers;Wireless Multiroom Speaker;Vinyl Records Set;"
                    "Headphone Amp;Pop Filter;Mic Stand;Instrument Cable;Guitar Case;Piano Bench"),
        "designer": ("concert-grade audio", "Concert Grand Piano;Baby Grand Piano;Handmade Violin;Vintage Electric Guitar;"
                     "Custom Shop Guitar;Professional Drum Kit;Silver Flute;Gold Trumpet;Professional Saxophone;Harp;"
                     "Pipe Organ;Tube Amplifier;Audiophile Turntable;Reference Speakers;Electrostatic Headphones;"
                     "Planar Headphones;Luxury Headphones;Audiophile DAC;Hi-Res Music Player;Luxury Soundbar;"
                     "Dolby Atmos System;Studio Condenser Microphone;Ribbon Microphone;Analog Synthesizer;"
                     "Vintage Organ;Luxury Speaker Cables;Concert Hall Speaker System;Handcrafted Cello;Luxury Record Cabinet;"
                     "Limited Vinyl Box Set;Luxury Music Box;Designer Bluetooth Speaker;Luxury Wireless Earbuds;"
                     "Hand-Wound Pickups Guitar;Luxury Piano Lamp;Professional Recording Booth;Luxury Mixing Desk;"
                     "Grand Harpsichord;Steinway-Style Upright;Luxury Headphone Amp"),
    },
    "videogames": {
        "budget": ("used games and accessories", "Used Game Console;Retro Plug-and-Play Console;Used Racing Game;Used Sports Game;"
                   "Used Adventure Game;Used Puzzle Game;Used Party Game;Used Platform Game;Controller Basic;"
                   "Controller Charging Cable;Rechargeable Battery Pack;Game Case Pack;Console Dust Cover;"
                   "Gaming Earbuds;Thumb Grips;Screen Protector for Handheld;Handheld Carrying Case;Game Card Holder;"
                   "Gift Card $10;Gift Card $25;Retro Game Cartridge;Arcade Stick Basic;Gaming Mouse Basic;"
                   "Gaming Keyboard Basic;Mouse Pad Large;Headset Stand;Controller Stand;HDMI Switch;Strategy Guide;"
                   "Game Poster;Game Keychain;Game Figurine;Game T-Shirt;Plush Game Character;Audio Game Collection;"
                   "Card Game;Trivia Game;Puzzle Cube;Kids Learning Game;Game Night Snacks"),
        "premium": ("new releases and gear", "Latest Game Console;Handheld Console;Digital Console;Console Bundle;New Adventure Game;"
                    "New Racing Game;New Sports Game;New Role-Playing Game;New Fighting Game;New Music Game;"
                    "Accessible Controller;Adaptive Controller Kit;Pro Controller;Racing Wheel;Flight Stick;"
                    "Gaming Headset;Wireless Gaming Headset;Gaming Monitor;Gaming Chair;Gaming Desk;Capture Card;"
                    "Streaming Microphone;Stream Deck;VR Headset Game Bundle;VR Game;Expanded Storage Card;"
                    "Charging Station;Gaming Router;Gaming Keyboard;Gaming Mouse;Game Subscription Year;Season Pass;"
                    "Collector's Edition Game;Gaming Backpack;Console Travel Case;Gaming Glasses;Fan Cooling Stand;"
                    "LED Light Bar;Dance Mat;Party Game Bundle"),
        "designer": ("collector and luxury gaming", "Limited Edition Console;Gold Controller;Custom Painted Controller;"
                     "Luxury Gaming PC;Racing Simulator Cockpit;Flight Simulator Cockpit;Full Arcade Cabinet;Pinball Machine;"
                     "Luxury Gaming Chair;Luxury Gaming Desk;Signed Collector's Edition;Sealed Vintage Game;"
                     "Retro Console Collection;Luxury Headset;Premium VR System;Haptic Gaming Vest;Gaming Recliner;"
                     "Luxury Game Room Sofa;Luxury Game Display Case;Statue Collector Figure;Concept Art Book;"
                     "Luxury Controller Case;Custom Arcade Stick;Luxury Racing Wheel;Luxury Gaming Monitor;"
                     "Gaming Projector;Luxury Sound System;Designer Gaming Mouse;Designer Gaming Keyboard;"
                     "Luxury Stream Setup;Gold Gift Card;Game Room Neon Sign;Luxury Console Stand;Luxury Charging Dock;"
                     "Designer Gaming Jacket;Luxury Card Table;Air Hockey Table;Luxury Foosball Table;"
                     "Luxury Billiards Table;Luxury Skee-Ball Machine"),
    },
    "toys": {
        "budget": ("pocket-money toys", "Bubble Wands;Sidewalk Chalk;Jump Rope;Bouncy Ball;Yo-Yo;Slinky;Play Dough Set;Crayons;"
                   "Coloring Book;Sticker Book;Toy Cars Pack;Plastic Army Figures;Toy Dinosaur;Stuffed Bear Small;"
                   "Rubber Duck;Kite;Water Guns;Squirt Toys;Beach Pail and Shovel;Frisbee;Paddle Ball;Marbles;"
                   "Jacks;Kazoo;Toy Whistle;Spinning Top;Finger Puppets;Toy Phone;Rattle;Stacking Cups;"
                   "Pop Tube;Fidget Spinner;Squishy Toy;Glow Bracelets;Party Favor Pack;Card Deck;Mini Puzzle;"
                   "Toy Tea Set;Toy Tool Set;Bath Boat"),
        "premium": ("toy store favorites", "Building Brick Set;Large Building Set;Wooden Train Set;Remote Control Car;Remote Control Truck;"
                    "Doll House;Fashion Doll;Baby Doll;Action Figure Set;Plush Unicorn;Talking Plush;Play Kitchen;"
                    "Toy Workbench;Ride-On Car;Scooter;Balance Bike;Tricycle;Wagon;Trampoline;Swing Set;"
                    "Science Kit;Microscope;Telescope Kids;Magic Kit;Art Easel;Musical Keyboard Toy;Toy Drum Set;"
                    "Board Game Classic;Strategy Board Game;Family Game Night Set;Braille Board Game;Tactile Puzzle;"
                    "Sound Puzzle;Marble Run;Magnetic Tiles;Robot Kit;Coding Robot;Puppet Theater;Dress-Up Trunk;Tent and Tunnel"),
        "designer": ("heirloom and collector toys", "Hand-Carved Rocking Horse;Heirloom Wooden Dollhouse;Porcelain Doll;"
                     "Collector Teddy Bear;Mohair Bear;Handmade Marionette;Wooden Noah's Ark;Antique Tin Toy;"
                     "Model Train Layout;Brass Steam Engine Model;Electric Ride-On Car Luxury;Children's Playhouse;"
                     "Luxury Tree House Kit;Designer Rocking Chair Kids;Collector Action Figure;Limited Edition Brick Set;"
                     "Collector Doll;Hand-Painted Nutcracker;Wooden Castle;Luxury Puppet Set;Heirloom Music Box;"
                     "Hand-Stitched Rag Doll;Luxury Tea Party Set;Silver Rattle Toy;Wooden Kitchen Luxury;"
                     "Luxury Stuffed Giraffe;Life-Size Plush Horse;Heirloom Chess Set;Collector Model Car;"
                     "Luxury Kite;Remote Control Yacht;Remote Control Plane;Collector Board Game;Magic Show Deluxe;"
                     "Luxury Science Lab;Luxury Art Studio Kids;Kids Grand Piano;Luxury Dress-Up Gowns;"
                     "Kids Carousel;Luxury Toy Chest"),
    },
    "books": {
        "budget": ("paperbacks and used books", "Used Paperback Novel;Mystery Paperback;Romance Paperback;Western Paperback;"
                   "Sci-Fi Paperback;Fantasy Paperback;Horror Paperback;Puzzle Book;Crossword Book;Word Search Book;"
                   "Sudoku Book;Coloring Book Adults;Kids Picture Book;Board Book;Early Reader;Chapter Book;"
                   "Comic Book;Graphic Novel;Joke Book;Cookbook Paperback;Pocket Dictionary;Pocket Bible;Devotional;"
                   "Magazine;Travel Guide;Audiobook CD;Large Print Novel;Braille Alphabet Book;Bookmark Set;"
                   "Book Light;Book Cover;Library Tote;Used Textbook;Study Guide;Activity Book;Sticker Story Book;"
                   "Bargain Bin Book;Classic Paperback;Poetry Paperback;Short Story Collection"),
        "premium": ("new releases and hardcovers", "Bestseller Hardcover;New Mystery Hardcover;New Thriller;Literary Fiction;"
                    "Historical Fiction;Biography;Memoir;Self-Help Book;Business Book;History Book;Science Book;"
                    "Nature Book;Art Book;Photography Book;Cookbook Hardcover;Gardening Book;Craft Book;Travel Book;"
                    "Faith Book;Study Bible;Kids Hardcover Series;Young Adult Novel;Fantasy Series Box Set;"
                    "Audiobook Subscription;Braille Book;Large Print Bestseller;Tactile Picture Book;Atlas;Encyclopedia;"
                    "Dictionary Hardcover;Thesaurus;Journal;Leather Notebook;Book Club Kit;Reading Pillow;Book Stand;"
                    "Signed Author Copy;E-Reader Cover;Book Subscription Box;Gift Card Bookstore"),
        "designer": ("rare and collectible books", "First Edition Classic;Signed First Edition;Leather-Bound Classics Set;"
                     "Antique Family Bible;Illuminated Manuscript Facsimile;Rare Atlas;Antique Map Book;"
                     "Collector's Shakespeare;Gilt-Edged Poetry Volume;Limited Edition Art Book;Fine Press Book;"
                     "Hand-Bound Journal;Rare Children's First Edition;Vintage Cookbook;Antique Encyclopedia Set;"
                     "Rare Science Text;Antique Braille Book;Folio Society Edition;Slipcased Collector Set;"
                     "Signed Photograph Book;Vintage Comic Book;Rare Graphic Novel;Autographed Letter;"
                     "Antique Hymnal;Gold-Leaf Bible;Collector Dictionary;Book Restoration Service;Custom Bookplate;"
                     "Library Ladder;Leather Bookends;Antique Book Press;Rare Poetry Manuscript;Antique Globe Book Box;"
                     "Hand-Marbled Paper Book;Calligraphy Book;Rare Travel Journal;Vintage Map Print;"
                     "Collector Bookmark;Book Preservation Case;Rare Book Appraisal"),
    },
    "crafts": {
        "budget": ("craft basics", "Construction Paper;Glue Sticks;School Glue;Scissors Kids;Markers;Colored Pencils;Crayons Big Box;"
                   "Watercolor Set;Tempera Paint;Paint Brushes Pack;Pipe Cleaners;Pom Poms;Googly Eyes;Craft Sticks;"
                   "Foam Sheets;Felt Squares;Glitter;Sequins;Beads Kit;Stickers Pack;Yarn Skein;Crochet Hook;"
                   "Knitting Needles;Embroidery Floss;Needle Set;Thread Spools;Hot Glue Gun;Glue Sticks for Gun;"
                   "Washi Tape;Stamps Set;Ink Pad;Stencils;Sketchbook;Tracing Paper;Clay;Mosaic Kit;Friendship Bracelet Kit;"
                   "Tie-Dye Kit;Shrink Film;Craft Storage Box"),
        "premium": ("hobby and sewing", "Sewing Machine;Fabric Bolts;Quilting Cotton;Rotary Cutter;Cutting Mat;Quilting Ruler;"
                    "Pattern Book;Dress Form;Serger Thread;Embroidery Hoop Set;Cross-Stitch Kit;Needlepoint Kit;"
                    "Merino Yarn;Cotton Yarn;Knitting Kit;Crochet Kit;Loom Kit;Spinning Wheel;Acrylic Paint Set;"
                    "Oil Paint Set;Canvas Panels;Stretched Canvas;Easel;Palette Knives;Pastel Set;Charcoal Set;"
                    "Calligraphy Pen Set;Scrapbook Kit;Die Cutting Machine;Vinyl Rolls;Heat Press;Resin Kit;"
                    "Candle Making Kit;Soap Making Kit;Jewelry Making Kit;Leather Craft Kit;Wood Burning Kit;"
                    "Model Kit;Pottery Tools;Tactile Craft Kit"),
        "designer": ("artist-grade supplies", "Professional Oil Paints;Artist Watercolors;Kolinsky Sable Brushes;Linen Canvas;"
                     "French Easel;Studio Easel;Pottery Wheel;Kiln;Glassblowing Kit;Stained Glass Kit;Silk Painting Kit;"
                     "Cashmere Yarn;Silk Yarn;Alpaca Yarn;Hand-Dyed Yarn;Rosewood Knitting Needles;Ebony Crochet Hooks;"
                     "Heirloom Quilting Frame;Luxury Sewing Machine;Embroidery Machine;Long-Arm Quilter;"
                     "Japanese Calligraphy Set;Gold Leaf Kit;Precious Metal Clay;Gemstone Beads;Sterling Wire;"
                     "Jewelry Bench;Sculpting Stone;Bronze Casting Kit;Artist Pastels;Handmade Paper;Fountain Pen Set;"
                     "Leather Sketchbook;Artist Drafting Table;Professional Airbrush;Luxury Art Supply Chest;"
                     "Weaving Floor Loom;Silk Fabric Bolt;Velvet Fabric Bolt;Lace Fabric Bolt"),
    },
    "party": {
        "budget": ("party supplies", "Balloons Pack;Helium Tank;Streamers;Banner;Paper Plates;Paper Cups;Napkins;Plastic Forks;"
                   "Tablecloth Plastic;Party Hats;Noisemakers;Confetti;Party Favors;Pinata;Pinata Candy;Goodie Bags;"
                   "Birthday Candles;Number Candles;Cake Topper;Gift Wrap;Gift Bags;Tissue Paper;Ribbon;Bows;"
                   "Greeting Cards;Glow Sticks;Halloween Costume;Halloween Decor;Easter Basket;Plastic Eggs;"
                   "Valentine Cards;Fourth of July Flags;Thanksgiving Napkins;St. Patrick's Hats;Graduation Banner;"
                   "Baby Shower Games;Bridal Shower Kit;Photo Props;Party Invitations;Thank You Cards"),
        "premium": ("seasonal decor", "Christmas Tree 7 Foot;Christmas Lights;Christmas Ornaments Set;Tree Topper Star;Tree Skirt;"
                    "Christmas Stockings;Nativity Set;Advent Calendar;Christmas Village;Wreath Lighted;Garland Lighted;"
                    "Inflatable Snowman;Light-Up Reindeer;Holiday Doormat;Menorah;Kwanzaa Kinara;New Year's Party Kit;"
                    "Halloween Animatronic;Fog Machine;Pumpkin Carving Kit;Fall Wreath;Harvest Decor;Easter Wreath;"
                    "Spring Garland;Patriotic Bunting;Party Lights;Balloon Arch Kit;Photo Backdrop;Dessert Table Set;"
                    "Party Tent;Chair Covers;Table Linens Party;Centerpieces;Candles Party;Bubble Machine;Karaoke Party Kit;"
                    "Party Speaker;Cotton Candy Machine;Snow Cone Machine;Chocolate Fountain"),
        "designer": ("event rentals and galas", "Gala Tent Rental;Chandelier Rental;Dance Floor Rental;Crystal Glassware Rental;"
                     "China Rental;Silver Charger Plates;Linen Rental;Chiavari Chairs Rental;Lounge Furniture Rental;"
                     "Stage Rental;Sound System Rental;Lighting Package;Live Band Booking;DJ Booking;String Quartet;"
                     "Wedding Arch;Flower Wall;Ice Sculpture;Champagne Tower;Custom Cake Design;Event Planner;"
                     "Catering Package;Photo Booth Rental;Fireworks Show;Carriage Rental;Limousine Rental;"
                     "Calligraphy Invitations;Custom Monogram Lighting;Luxury Party Favors;Designer Christmas Tree;"
                     "Crystal Ornament Set;Luxury Advent Calendar;Hand-Painted Nativity;Snow Machine Rental;"
                     "Santa Visit Booking;Luxury Gift Wrapping;Balloon Artist;Magician Booking;Ballroom Rental;Red Carpet Kit"),
    },
    "sports": {
        "budget": ("backyard sports", "Playground Ball;Kickball;Wiffle Ball Set;Foam Football;Junior Basketball;Mini Hoop;"
                   "Badminton Set;Volleyball Set;Croquet Set;Bocce Set;Horseshoes Set;Cornhole Boards;Ladder Toss;"
                   "Tetherball;Spike Ball Set;Hula Hoop;Pogo Stick;Roller Skates;Kids Helmet;Knee and Elbow Pads;"
                   "Swim Noodles;Pool Float;Inflatable Pool;Goggles Kids;Fishing Pole Kids;Tackle Box Basic;"
                   "Jump Rope Speed;Stopwatch;Whistle;Cones Set;Agility Ladder;Ball Pump;Sports Water Bottle;"
                   "Sports Bag;Baseball Glove Youth;Tee Ball Set;Soccer Ball Size 4;Practice Golf Balls;Beep Ball;"
                   "Goalball Ball with Bells"),
        "premium": ("team and court sports", "Leather Basketball;Official Football;Match Soccer Ball;Volleyball Indoor;Softball Glove;"
                    "Baseball Bat Aluminum;Batting Helmet;Catcher's Gear;Hockey Stick;Hockey Skates;Figure Skates;"
                    "Lacrosse Stick;Field Hockey Stick;Tennis Racket;Pickleball Paddle Set;Racquetball Racket;"
                    "Squash Racket;Table Tennis Table;Ping Pong Paddles;Golf Club Set;Golf Bag;Golf Rangefinder;"
                    "Bowling Ball;Bowling Bag;Archery Bow;Arrows Dozen;Archery Target;Boxing Gloves;Heavy Bag;"
                    "Martial Arts Uniform;Wrestling Shoes;Skateboard;Longboard;Inline Skates;Snowboard;Skis and Bindings;"
                    "Ski Boots;Sled;Basketball Hoop In-Ground;Soccer Goal"),
        "designer": ("elite and pro gear", "Custom Fitted Golf Clubs;Tour Golf Bag;Carbon Fiber Bicycle;Pro Tennis Racket;"
                     "Custom Bowling Ball;Pro Baseball Glove;Maple Pro Bat;Carbon Hockey Stick;Custom Skates;"
                     "Olympic Barbell Set;Luxury Home Gym;Smart Rowing Machine;Smart Treadmill;Pro Archery Bow;"
                     "Carbon Arrows;Pro Fencing Kit;Luxury Billiards Cue;Pro Boxing Ring Bag;Racing Kayak;"
                     "Competition Paddleboard;Pro Ski Set;Pro Snowboard;Luxury Golf Cart;Golf Simulator;"
                     "Pro Basketball Hoop;Indoor Court Flooring;Pro Pickleball Paddle;Equestrian Saddle;Riding Helmet;"
                     "Polo Mallet;Pro Surfboard;Wetsuit Pro;Signed Jersey;Signed Baseball;Signed Football;"
                     "Championship Ring Replica;Luxury Sports Watch;Pro Cycling Kit;Pro Running Spikes;Luxury Sports Duffel"),
    },
    "outdoor": {
        "budget": ("camping basics", "Dome Tent 2-Person;Sleeping Bag Summer;Sleeping Pad Foam;Camp Pillow;Flashlight;Lantern Battery;"
                   "Headlamp;Camp Chair Basic;Cooler Small;Water Jug;Camp Cup;Mess Kit;Camp Utensils;Matches Waterproof;"
                   "Lighter;Fire Starter;Bug Spray;Sunscreen;First Aid Kit Small;Emergency Blanket;Poncho;Whistle;"
                   "Compass;Paracord;Tarp;Bungee Cords;Duct Tape;Trash Bags;Folding Shovel;Hatchet;Pocket Knife;"
                   "Marshmallow Sticks;Hammock Basic;Binoculars Basic;Water Bottle;Bandana;Trail Mix;Camp Soap;"
                   "Tent Stakes;Lantern Hook"),
        "premium": ("hiking and backpacking", "Backpacking Tent;Four-Season Tent;Down Sleeping Bag;Inflatable Sleeping Pad;"
                    "Hiking Backpack 50L;Daypack;Trekking Poles;Hiking Boots Waterproof;Camp Stove;Fuel Canister;"
                    "Cook Set Titanium;Water Filter;Water Purifier;Bear Canister;GPS Handheld;Satellite Communicator;"
                    "Talking Compass;Solar Charger;Portable Power Station;Camp Kitchen Table;Cot;Roof Top Tent;"
                    "Hammock with Bug Net;Rain Fly;Merino Base Layers;Rain Shell;Gaiters;Microspikes;Avalanche Beacon;"
                    "Climbing Harness;Climbing Rope;Carabiners Set;Kayak;Canoe;Paddle;Life Jacket;Fishing Rod;"
                    "Fishing Reel;Tackle Box;Waders"),
        "designer": ("expedition grade", "Expedition Tent;Arctic Sleeping Bag;Luxury Glamping Tent;Canvas Bell Tent;"
                     "Wood-Burning Tent Stove;Luxury Camp Furniture Set;Teak Camp Table;Leather Camp Chair;"
                     "Expedition Backpack;Custom Hiking Boots;Expedition Parka;Mountaineering Boots;Ice Axe;Crampons;"
                     "Oxygen System;Satellite Phone;Luxury Binoculars;Rangefinder Binoculars;Night Vision Goggles;"
                     "Overland Vehicle Kit;Off-Grid Solar System;Luxury Cooler;Cast Iron Camp Cookware;"
                     "Luxury Fly Fishing Rod;Hand-Built Fly Reel;Cedar Canoe;Carbon Kayak;Luxury Paddleboard;"
                     "Luxury Hammock;Luxury Campfire Grill;Luxury Fire Pit;Luxury Trekking Poles;Expedition Duffel;"
                     "Luxury Headlamp;Luxury Water Purifier;Luxury Camp Lantern;Luxury Wool Blanket;Luxury Picnic Set;"
                     "Luxury Field Watch;Guided Expedition Package"),
    },
    "pets": {
        "budget": ("pet basics", "Dry Dog Food Bag;Dry Cat Food Bag;Canned Dog Food;Canned Cat Food;Dog Treats;Cat Treats;"
                   "Rawhide Chews;Dental Chews;Cat Litter;Litter Scoop;Litter Box;Poop Bags;Leash;Collar;ID Tag;"
                   "Food Bowl;Water Bowl;Tennis Balls;Squeaky Toy;Rope Toy;Cat Wand Toy;Catnip;Scratching Pad;"
                   "Pet Bed Small;Pet Blanket;Pet Shampoo;Brush;Nail Clippers;Flea Comb;Training Pads;"
                   "Fish Food;Fish Bowl;Bird Seed;Hamster Food;Hamster Bedding;Chew Sticks Small Pets;"
                   "Pet Wipes;Odor Spray;Lint Roller;Pet Carrier Basic"),
        "premium": ("pet health and comfort", "Grain-Free Dog Food;Grain-Free Cat Food;Fresh Pet Food;Freeze-Dried Treats;"
                    "Orthopedic Dog Bed;Heated Pet Bed;Cat Tree;Cat Condo;Self-Cleaning Litter Box;Automatic Feeder;"
                    "Pet Fountain;Harness;Retractable Leash;Reflective Collar;GPS Collar;Pet Camera;Dog Crate;"
                    "Dog Gate;Pet Stroller;Car Seat Cover for Dogs;Pet Seat Belt;Dog Life Jacket;Dog Raincoat;"
                    "Dog Boots;Puzzle Feeder;Interactive Laser Toy;Aquarium 20 Gallon;Aquarium Filter;Bird Cage;"
                    "Rabbit Hutch;Guinea Pig Habitat;Reptile Terrarium;Heat Lamp;Grooming Kit;Pet Clippers;"
                    "Joint Supplement;Calming Chews;Pet First Aid Kit;Guide Dog Harness;Guide Dog Relief Bags"),
        "designer": ("pampered pet luxury", "Designer Dog Bed;Velvet Cat Bed;Luxury Pet Sofa;Designer Collar;Crystal Collar;"
                     "Leather Leash;Designer Harness;Cashmere Dog Sweater;Designer Dog Coat;Luxury Pet Carrier;"
                     "Designer Pet Stroller;Gourmet Pet Meals;Organic Pet Treats;Pet Birthday Cake;Luxury Pet Spa Day;"
                     "Pet Portrait;Gold Pet Tag;Designer Pet Bowls;Marble Feeding Station;Luxury Cat Tree;"
                     "Designer Dog House;Pet Perfume;Luxury Pet Shampoo;Pet Jewelry;Designer Pet Bandana;"
                     "Luxury Aquarium;Custom Bird Aviary;Luxury Reptile Habitat;Luxury Pet Car Seat;Designer Pet Blanket;"
                     "Luxury Pet Robe;Silk Pet Pillow;Luxury Pet Toy Set;Designer Dog Boots;Pet Tuxedo;Pet Wedding Dress;"
                     "Luxury Pet Tent;Pet Concierge Service;Luxury Guide Dog Harness;Luxury Pet Memorial"),
    },
    "garden": {
        "budget": ("seeds and garden basics", "Vegetable Seeds;Flower Seeds;Herb Seeds;Potting Soil;Garden Soil;Mulch Bag;Compost;"
                   "Plant Food;Plastic Pots;Seed Starter Tray;Watering Can;Garden Hose;Hose Nozzle;Sprinkler;"
                   "Garden Gloves;Hand Trowel;Hand Rake;Pruning Shears;Kneeling Pad;Plant Markers;Tomato Cages;"
                   "Plant Stakes;Garden Twine;Bird Feeder;Bird Seed Bag;Hummingbird Feeder;Wind Spinner;Garden Gnome;"
                   "Solar Stake Light;Weed Killer;Bug Killer;Grass Seed;Fertilizer Bag;Lawn Edging;Landscape Fabric;"
                   "Rain Gauge;Succulent Pot;Houseplant Small;Cactus;Bulbs Pack"),
        "premium": ("landscape and greenhouse", "Raised Garden Bed;Greenhouse Kit;Cold Frame;Compost Tumbler;Rain Barrel;Drip Irrigation Kit;"
                    "Hose Reel;Soaker Hose;Lawn Mower Push;Electric Mower;String Trimmer;Leaf Blower;Hedge Trimmer;"
                    "Wheelbarrow;Garden Cart;Shovel;Spade;Hoe;Garden Fork;Pruning Saw;Loppers;Fruit Tree;Rose Bush;"
                    "Hydrangea;Lavender Plant;Hanging Basket;Ceramic Planters;Trellis;Arbor;Garden Bench;Bird Bath;"
                    "Fountain;Pond Kit;Fire Pit;Patio Umbrella;Outdoor Rug;Outdoor Lighting Kit;Fence Panels;"
                    "Herb Garden Kit;Indoor Grow Light"),
        "designer": ("botanical luxury", "Glass Conservatory;Orangery Kit;Rare Orchid;Bonsai Tree;Japanese Maple;Olive Tree;"
                     "Mature Palm Tree;Rare Rose Collection;Topiary;Espalier Fruit Tree;Stone Fountain;Marble Statue;"
                     "Bronze Garden Sculpture;Teak Garden Furniture;Wrought Iron Gazebo;Garden Pavilion;Koi Pond Kit;"
                     "Koi Fish;Robot Lawn Mower;Smart Irrigation;Copper Watering Can;Hand-Forged Tools;Luxury Planters;"
                     "Terracotta Urns;Garden Labyrinth Plan;Landscape Design Service;Water Garden;Rock Garden Stones;"
                     "Outdoor Kitchen;Pizza Oven Garden;Pergola;Luxury Hammock Stand;Garden Fire Table;"
                     "Luxury Bird House;Sensory Garden Kit;Fragrance Garden Plants;Luxury Greenhouse Heater;"
                     "Rare Seed Collection;Luxury Garden Lighting;Heirloom Tree"),
    },
    "hardware": {
        "budget": ("hardware basics", "Hammer;Screwdriver Set;Tape Measure;Adjustable Wrench;Pliers;Utility Knife;Level;"
                   "Nails Assortment;Screws Assortment;Wall Anchors;Picture Hanging Kit;Duct Tape;Electrical Tape;"
                   "Super Glue;Wood Glue;Sandpaper Pack;Paint Roller;Paint Brushes;Drop Cloth;Painter's Tape;"
                   "Interior Paint Gallon;Spackle;Putty Knife;Caulk;Caulk Gun;WD-40;Plunger;Pipe Wrench;"
                   "Zip Ties;Extension Cord;Light Switch;Outlet Cover;Furnace Filter;Smoke Detector;Batteries 9V;"
                   "Work Gloves;Safety Glasses;Step Stool;Flashlight;Toolbox Plastic"),
        "premium": ("power tools", "Cordless Drill;Impact Driver;Circular Saw;Jigsaw;Reciprocating Saw;Miter Saw;Table Saw;"
                    "Orbital Sander;Belt Sander;Router;Oscillating Tool;Angle Grinder;Heat Gun;Nail Gun;Air Compressor;"
                    "Shop Vacuum;Workbench;Tool Chest;Socket Set;Wrench Set;Ratchet Set;Torque Wrench;Stud Finder;"
                    "Laser Level;Talking Tape Measure;Multimeter;Wire Stripper;Ladder 6 Foot;Extension Ladder;"
                    "Pressure Washer;Paint Sprayer;Tile Saw;Wet Saw;Clamps Set;Chisel Set;Hand Plane;Vise;"
                    "Battery Pack;Fast Charger;Tool Bag"),
        "designer": ("master builder", "Professional Table Saw;Cabinet Saw;Bandsaw;Planer;Jointer;Lathe;Drill Press;"
                     "CNC Router;Laser Engraver;Welding Machine;Plasma Cutter;Dust Collection System;"
                     "Professional Tool Chest;Rolling Tool Cabinet;Japanese Hand Saws;Hand-Forged Chisels;"
                     "Brass Hand Plane;Master Woodworking Bench;Luxury Tool Wall;Professional Socket Set;"
                     "Professional Laser Measure;Thermal Camera;Pipe Threader;Concrete Mixer;Scaffolding;"
                     "Electric Wheelbarrow;Mini Excavator Rental;Skid Steer Rental;Timber Frame Kit;Log Cabin Kit;"
                     "Luxury Workshop Shed;Professional Paint System;Copper Plumbing Kit;Smart Home Wiring Kit;"
                     "Solar Panel Kit;Home Battery;Generator Whole-House;Luxury Door Hardware;Brass Fixtures Set;"
                     "Custom Staircase Kit"),
    },
    "autoacc": {
        "budget": ("car care basics", "Car Wash Soap;Microfiber Towels;Tire Shine;Glass Cleaner;Air Freshener Car;Floor Mats Rubber;"
                   "Seat Covers Basic;Steering Wheel Cover;Sun Shade;Ice Scraper;Snow Brush;Wiper Blades;"
                   "Windshield Washer Fluid;Motor Oil Quart;Coolant;Tire Pressure Gauge;Jumper Cables;Tow Strap;"
                   "Emergency Kit;First Aid Kit Car;Phone Mount;Car Charger;Trash Can Car;Organizer Seat Back;"
                   "Trunk Organizer;Cup Holder Insert;Key Chain;License Plate Frame;Bumper Sticker;Car Vacuum Small;"
                   "Fuses Pack;Bulbs Headlight;Duct Tape Auto;Funnel;Gas Can;Oil Filter;Air Filter;Cabin Filter;"
                   "Spark Plugs;Tire Patch Kit"),
        "premium": ("upgrades and electronics", "Dash Camera;Backup Camera;Car Stereo;Car Speakers;Subwoofer Car;Amplifier Car;"
                    "Remote Starter;Bluetooth Car Adapter;Radar Detector;Tire Inflator;Battery Charger;Jump Starter Pack;"
                    "OBD2 Scanner;Talking GPS;Seat Covers Leather;All-Weather Floor Liners;Cargo Liner;Roof Rack;"
                    "Cargo Box;Bike Rack;Hitch;Trailer Wiring;Tonneau Cover;Running Boards;Mud Flaps;Floor Jack;"
                    "Jack Stands;Creeper;Torque Wrench Auto;Polisher;Ceramic Coating Kit;Clay Bar Kit;Headlight Restoration Kit;"
                    "LED Headlights;Fog Lights;Heated Seat Cushion;Car Cooler;Car Refrigerator;Pet Car Barrier;Kids Car Mirror"),
        "designer": ("luxury auto boutique", "Custom Leather Interior;Alcantara Steering Wheel;Carbon Fiber Trim Kit;Forged Wheels;"
                     "Performance Exhaust;Performance Tires;Luxury Car Cover;Indoor Car Cover;Premium Sound System;"
                     "Luxury Floor Mats;Custom Paint Job;Paint Protection Film;Window Tint Premium;Luxury Car Fragrance;"
                     "Designer Key Fob Case;Luxury Driving Gloves;Driving Shoes;Car Detailing Package;"
                     "Garage Lift;Garage Flooring;Garage Cabinets;Car Display Turntable;Battery Tender Luxury;"
                     "Luxury Roof Box;Carbon Bike Rack;Racing Seats;Racing Harness;Roll Cage;Track Day Package;"
                     "Driving School Course;Chauffeur Service;Luxury Car Seat Kids;Rear Seat Entertainment;"
                     "Starlight Headliner;Massage Seat Upgrade;Luxury Picnic Trunk Set;Crystal Gear Knob;"
                     "Luxury Car Care Kit;Classic Car Restoration;Collector License Plate"),
    },
    "office": {
        "budget": ("school supplies", "Notebook Spiral;Composition Book;Loose Leaf Paper;Pencils No. 2;Pens Ballpoint;Erasers;"
                   "Pencil Case;Pencil Sharpener;Highlighters;Ruler;Protractor;Compass Drawing;Glue Stick;Scissors;"
                   "Folders Pack;Binder 1 Inch;Dividers;Index Cards;Sticky Notes;Paper Clips;Rubber Bands;Stapler;"
                   "Staples;Tape Dispenser;Lunch Box;Backpack School;Calculator Basic;Dry Erase Markers;Mini Whiteboard;"
                   "Flash Cards;Book Covers;Planner Student;Crayons School;Colored Pencils School;Graph Paper;"
                   "Braille Paper;Bold Line Paper;Large Print Planner;Signature Guide;Writing Guide"),
        "premium": ("home office", "Desk Organizer;Filing Box;Label Maker;Laminator;Paper Shredder;Printer Paper Case;"
                    "Ink Cartridges;Toner Cartridge;Envelopes Box;Shipping Labels;Packing Tape;Postal Scale;"
                    "Desk Lamp LED;Monitor Riser;Ergonomic Footrest;Wrist Rest;Chair Mat;Whiteboard Large;"
                    "Cork Board;Wall Calendar;Desk Calendar;Day Planner;Fountain Pen;Gel Pen Set;Mechanical Pencils;"
                    "Leather Portfolio;Business Card Holder;Document Scanner Portable;Bookshelf Office;Desk Drawer Unit;"
                    "Electric Stapler;Electric Pencil Sharpener;Hole Punch;Paper Trimmer;Binding Machine;"
                    "Talking Label Reader;Braille Labeler;Video Magnifier;Noise Canceling Headset Office;Webcam HD"),
        "designer": ("executive stationery", "Engraved Fountain Pen;Gold Nib Pen;Luxury Rollerball;Leather Desk Set;"
                     "Mahogany Desk Organizer;Crystal Paperweight;Engraved Stationery;Monogrammed Note Cards;"
                     "Wax Seal Kit;Letterpress Cards;Leather Journal;Leather Planner;Silver Letter Opener;"
                     "Brass Desk Clock;Executive Desk Lamp;Luxury Pen Case;Ink Bottle Set;Handmade Paper Ream;"
                     "Calligraphy Service;Leather Briefcase;Leather Document Folder;Designer Laptop Bag;"
                     "Silver Business Card Case;Executive Globe;Luxury Desk Pad;Crystal Inkwell;Gold Paper Clips;"
                     "Designer Stapler;Luxury Bookends;Custom Embosser;Luxury Wall Planner;Designer Desk Chair;"
                     "Executive Bookcase;Luxury File Cabinet;Hand-Bound Ledger;Luxury Calendar;Gold Pencil Set;"
                     "Luxury Notebook Cover;Executive Gift Set;Signature Stamp"),
    },
    "candy": {
        "budget": ("penny candy", "Gummy Bears;Gummy Worms;Sour Strips;Lollipops Bag;Hard Candy Mix;Bubble Gum;Jelly Beans;"
                   "Licorice Ropes;Candy Necklace;Candy Buttons;Rock Candy;Cotton Candy Tub;Pixie Sticks;Taffy;"
                   "Root Beer Barrels;Butterscotch Discs;Peppermints;Spearmint Leaves;Candy Corn;Candy Canes;"
                   "Chocolate Coins;Mini Chocolate Bars;Peanut Butter Cups;Malted Milk Balls;Chocolate Raisins;"
                   "Lemon Drops;Cinnamon Hearts;Gumdrops;Mint Lentils;Sour Gummy Rings;Sugar-Free Candy;"
                   "Popcorn Balls;Caramel Squares;Ring Pops;Gum Balls;Candy Bracelets;Wax Bottles;Fruit Chews;"
                   "Marshmallow Peeps;Candy Bag Fill Your Own"),
        "premium": ("fudge and confections", "Fudge Chocolate;Fudge Peanut Butter;Fudge Maple;Saltwater Taffy Box;Caramel Apples;"
                    "Chocolate Covered Pretzels;Chocolate Covered Strawberries;Toffee;Peanut Brittle;Almond Bark;"
                    "Turtles;Truffles Box;Bonbons;Chocolate Bark;Chocolate Covered Cherries;Divinity;Pralines;"
                    "Rocky Road;Chocolate Bunny;Chocolate Santa;Gingerbread Cookies;Decorated Sugar Cookies;Macarons;"
                    "Cake Pops;Marshmallow Pops;Candy Apples;Kettle Corn;Caramel Corn;Gourmet Jelly Beans;"
                    "Licorice Allsorts;Gummy Candy Box;Hot Cocoa Bombs;Chocolate Gift Tin;Candy Bouquet;"
                    "Holiday Candy Tray;Sugar-Free Chocolate;Dark Chocolate Bar;Milk Chocolate Bar;White Chocolate Bar;Peppermint Bark"),
        "designer": ("chocolatier", "Single-Origin Chocolate Bar;Belgian Truffles;Swiss Pralines;French Bonbons;Gold Leaf Truffles;"
                     "Champagne Truffles;Hand-Painted Chocolates;Chocolate Sculpture;Luxury Chocolate Box;"
                     "Marrons Glaces;Candied Citrus Peel;Turkish Delight;Japanese Wagashi;Italian Torrone;"
                     "Spanish Turron;Swiss Chocolate Assortment;Ruby Chocolate Bar;Drinking Chocolate;"
                     "Chocolate Tasting Flight;Caviar Chocolate;Saffron Chocolate;Rose Petal Chocolate;"
                     "Lavender Caramels;Sea Salt Caramels;Bourbon Truffles;Hazelnut Gianduja;Chocolate Covered Figs;"
                     "Luxury Advent Calendar Chocolate;Chocolate Christmas Tree;Chocolate Gift Tower;"
                     "Personalized Chocolate Bar;Chocolate Making Class;Luxury Macaron Tower;Candied Violets;"
                     "Luxury Hot Chocolate Set;Chocolate Fountain Kit;Chocolate Covered Nuts;Luxury Marzipan;"
                     "Gold Foil Chocolate Coins;Chocolate Subscription"),
    },
    "gourmet": {
        "budget": ("snack shack", "Potato Chips;Tortilla Chips;Salsa;Pretzels;Popcorn;Cheese Puffs;Crackers;Peanuts;Trail Mix;"
                   "Granola Bars;Beef Jerky;Fruit Snacks;Cookies Pack;Snack Cakes;Soda Six-Pack;Juice Boxes;"
                   "Bottled Water;Sports Drink;Energy Drink;Iced Tea;Instant Noodles;Microwave Popcorn;Mac and Cheese Cup;"
                   "Canned Soup;Peanut Butter;Jelly;Bread Loaf;Cereal Box;Oatmeal Packets;Applesauce Cups;"
                   "Pudding Cups;Gelatin Cups;Sunflower Seeds;Pork Rinds;Rice Cakes;Veggie Straws;Cheese Crackers;"
                   "Hot Sauce;Ketchup;Mustard"),
        "premium": ("specialty pantry", "Extra Virgin Olive Oil;Balsamic Vinegar;Artisan Pasta;Pasta Sauce Jar;Pesto;Sun-Dried Tomatoes;"
                    "Artisan Bread;Sourdough Starter;Aged Cheddar;Brie;Gouda;Salami;Prosciutto;Charcuterie Box;"
                    "Olives Jar;Pickles Jar;Honey Raw;Maple Syrup;Jam Artisan;Nut Butter Almond;Granola Artisan;"
                    "Coffee Beans;Loose Leaf Tea;Hot Cocoa Mix;Spice Set;Sea Salt;Pepper Grinder;Barbecue Sauce;"
                    "Steak Seasoning;Smoked Salmon;Mixed Nuts Roasted;Dried Fruit;Kettle Chips;Gourmet Popcorn;"
                    "Sparkling Cider;Kombucha;Cold Brew;Gift Basket Snacks;Fruit Basket;Cheese Board Set"),
        "designer": ("fine foods", "Caviar Tin;Black Truffle;White Truffle;Truffle Oil;Saffron Threads;Wagyu Beef;Foie Gras;"
                     "Jamon Iberico;Aged Parmigiano;Rare Cheese Wheel;Smoked Sturgeon;King Crab;Lobster Tails;"
                     "Manuka Honey;Aged Balsamic;Rare Olive Oil;Vanilla Beans Premium;Matcha Ceremonial;Rare Oolong Tea;"
                     "Jamaican Blue Mountain Coffee;Kopi Luwak Alternative Coffee;Artisan Chocolate Spread;Fleur de Sel;"
                     "Smoked Salt Set;Gold Leaf Flakes;Edible Flowers;Gourmet Gift Hamper;Luxury Charcuterie;"
                     "Dry-Aged Steaks;Heritage Turkey;Christmas Ham;Plum Pudding;Panettone;Stollen;Fruitcake Luxury;"
                     "Sparkling Grape Juice Premium;Artisan Crackers;Luxury Nut Mix;Private Chef Dinner;Truffle Salt"),
    },
    "health": {
        "budget": ("pharmacy basics", "Pain Reliever;Fever Reducer;Allergy Tablets;Cold Medicine;Cough Drops;Cough Syrup;Antacid;"
                   "Bandages Pack;Gauze;Medical Tape;Antibiotic Ointment;Hydrocortisone Cream;Thermometer;"
                   "Hot and Cold Pack;Heating Pad;Vitamins Daily;Vitamin C;Vitamin D;Fish Oil;Fiber Supplement;"
                   "Eye Drops;Saline Spray;Lip Balm;Sunscreen;Aloe Gel;Cotton Balls;Rubbing Alcohol;Hydrogen Peroxide;"
                   "Hand Sanitizer;Face Masks;Pill Organizer;Pill Cutter;Reading Glasses Pharmacy;Ear Plugs;"
                   "Foot Pads;Insoles Gel;Knee Brace;Wrist Brace;Ankle Brace;Ice Bag"),
        "premium": ("home health care", "Talking Blood Pressure Monitor;Talking Glucose Meter;Talking Thermometer;Talking Scale;"
                    "Pulse Oximeter;Nebulizer;Humidifier Cool Mist;CPAP Cleaner;TENS Unit;Massage Cushion;"
                    "Foot Massager;Compression Stockings;Back Brace;Posture Corrector;Cane;Folding White Cane;"
                    "Walker Rolling;Shower Chair;Grab Bars;Raised Toilet Seat;Bed Rail;Reacher Grabber;"
                    "Talking Pill Reminder;Medication Lock Box;Large Print Pill Box;Hearing Amplifier;Magnifier;"
                    "First Aid Kit Large;Wound Care Kit;Probiotics;Protein Powder;Collagen;Melatonin;Elderberry;"
                    "Electrolyte Mix;Blood Pressure Cuff Large;Heart Rate Monitor;Sleep Aid Machine;Red Light Therapy;Air Purifier Medical"),
        "designer": ("apothecary prestige", "Apothecary Herbal Tea Set;Luxury Vitamin Pack;Personalized Supplement Plan;"
                     "Luxury Massage Chair;Infrared Sauna Blanket;Cold Plunge Tub;Hyperbaric Session;Luxury Sleep Tracker;"
                     "Smart Health Scale;Luxury Blood Pressure Watch;Luxury Compression Boots;Percussion Massager Pro;"
                     "Luxury Acupressure Mat;Luxury Essential Oil Collection;Luxury Humidifier;Medical Grade Air Purifier;"
                     "Luxury Walking Cane;Carbon Fiber White Cane;Luxury Rollator;Luxury Bath Lift;Concierge Doctor Visit;"
                     "Luxury First Aid Case;Luxury Herbal Balm;Luxury CBD-Free Bath Soak;Luxury Eye Mask Heated;"
                     "Luxury Neck Massager;Luxury Foot Spa;Luxury Posture Chair;Luxury Sleep Pillow;Luxury Wellness Retreat;"
                     "Luxury Meditation Cushion;Luxury Light Therapy Lamp;Luxury Hearing Aids;Luxury Reading Glasses;"
                     "Luxury Pill Case;Luxury Thermometer;Luxury Health Journal;Luxury Electrolyte Set;"
                     "Luxury Spa Robe Medical;Luxury Recovery Kit"),
    },
    "eyewear": {
        "budget": ("readers and sunglasses", "Reading Glasses 1.0;Reading Glasses 1.5;Reading Glasses 2.0;Reading Glasses 2.5;"
                   "Reading Glasses 3.0;Blue Light Glasses;Kids Sunglasses;Aviator Sunglasses;Wayfarer Sunglasses;"
                   "Sport Sunglasses;Clip-On Sunglasses;Fit-Over Sunglasses;Safety Glasses;Swim Goggles;Eyeglass Chain;"
                   "Glasses Case;Microfiber Cloths;Lens Cleaner Spray;Eyeglass Repair Kit;Nose Pads;Contact Lens Case;"
                   "Contact Solution;Rewetting Drops;Eye Mask;Eye Patch;Magnifying Glass;Pocket Magnifier;"
                   "Lighted Magnifier;Glasses Strap Sports;Kids Glasses Strap;Anti-Fog Spray;Cleaning Wipes;"
                   "Readers 3-Pack;Folding Readers;Cat-Eye Sunglasses;Round Sunglasses;Shield Sunglasses;"
                   "Polarized Clip-Ons;Glasses Holder Stand;Sleep Mask Contoured"),
        "premium": ("optical shop", "Eye Exam;Prescription Glasses;Progressive Lenses;Bifocals;Transition Lenses;Anti-Glare Coating;"
                    "Prescription Sunglasses;Contact Lenses Monthly;Contact Lenses Daily;Toric Contacts;Titanium Frames;"
                    "Rimless Frames;Acetate Frames;Kids Flexible Frames;Sports Prescription Goggles;Computer Glasses;"
                    "Low Vision Exam;Low Vision Glasses;Telescope Glasses;Prism Glasses;Tinted Filter Glasses;"
                    "Light Sensitivity Glasses;Wraparound Sunglasses Low Vision;Handheld Video Magnifier;"
                    "Stand Magnifier;Hard Glasses Case;Polarized Sunglasses Premium;Ski Goggles Prescription;"
                    "Swim Goggles Prescription;Frame Adjustment;Lens Replacement;Glasses Insurance;Eye Vitamins;"
                    "Dry Eye Kit;Warm Compress Mask;Blink Drops;Eyelid Wipes;Prescription Safety Glasses;"
                    "Driving Glasses;Night Driving Glasses"),
        "designer": ("vision luxury", "Designer Frames;Designer Sunglasses Luxury;Gold Frames;Titanium Designer Frames;"
                     "Buffalo Horn Frames;Wooden Frames;Hand-Made Acetate Frames;Diamond-Accent Frames;Designer Readers;"
                     "Luxury Progressive Lenses;Luxury Lens Coating;Custom Fitted Frames;Designer Aviators;"
                     "Designer Cat-Eye Frames;Luxury Sport Sunglasses;Luxury Ski Goggles;Leather Glasses Case;"
                     "Silver Glasses Chain;Pearl Glasses Chain;Luxury Cleaning Kit;Designer Contact Lens Case;"
                     "Smart Glasses;Audio Sunglasses;AI Vision Glasses for the Blind;Luxury Magnifier;"
                     "Luxury Video Magnifier;Luxury Low Vision Kit;Designer Blue Light Glasses;Luxury Kids Frames;"
                     "Designer Rimless Frames;Luxury Clip-On Set;Designer Shield Sunglasses;Luxury Eye Exam;"
                     "Luxury Eye Spa Treatment;Designer Glasses Stand;Luxury Lens Upgrade;Luxury Frame Engraving;"
                     "Luxury Travel Eyewear Case;Designer Opera Glasses;Antique Spectacles"),
    },
    "gifts": {
        "budget": ("small gifts", "Greeting Card;Gift Mug;Keychain Gift;Magnet Gift;Photo Frame Gift;Candle Gift;Socks Gift;"
                   "Stress Ball;Novelty Pen;Mini Plant;Bookmark Gift;Coaster Set;Ornament;Snow Globe Small;"
                   "Postcard Set;Souvenir Spoon;Tote Bag Gift;Bracelet Gift;Fridge Magnet Set;Puzzle Small;"
                   "Notepad Gift;Lip Balm Set;Hand Cream Gift;Mini Speaker;Phone Stand Gift;Car Air Freshener Gift;"
                   "Joke Gift;Wind-Up Toy;Mini Calendar;Thank You Gift;Teacher Gift;Coworker Gift;Stocking Stuffer;"
                   "Gift Card Holder;Gift Bag Small;Ribbon Spool;Tissue Pack;Name Mug;Birthstone Charm;Lucky Penny Token"),
        "premium": ("keepsakes and personalized gifts", "Engraved Picture Frame;Personalized Ornament;Custom Photo Blanket;"
                    "Engraved Watch;Monogrammed Tote;Personalized Cutting Board;Custom Star Map;Family Tree Print;"
                    "Engraved Jewelry Box;Memory Box;Baby Keepsake Box;Wedding Keepsake;Anniversary Gift;"
                    "Graduation Gift;Retirement Gift;Memorial Wind Chime;Music Box;Snow Globe Musical;Figurine;"
                    "Crystal Award;Recordable Storybook;Voice Recording Teddy Bear;Talking Photo Album;"
                    "Braille Greeting Card;Braille Jewelry;Tactile Map Gift;Birthday Box;Spa Gift Set;Wine Glass Set Gift;"
                    "Gourmet Gift Box;Coffee Gift Set;Tea Gift Set;Hobby Gift Box;Experience Gift Card;"
                    "Personalized Calendar;Custom Pet Portrait;Engraved Flask;Custom Bobblehead;Name Necklace Gift;Love Letter Box"),
        "designer": ("heritage heirlooms", "Crystal Vase Heirloom;Sterling Silver Tea Set;Antique Clock Heirloom;"
                     "Hand-Painted Porcelain;Faberge-Style Egg;Heirloom Quilt Gift;Family Crest Ring;Engraved Silver Tray;"
                     "Antique Jewelry Box;Heirloom Chess Set Gift;Fine China Gift;Crystal Figurine;Bronze Statue Gift;"
                     "Collector Coin Set;Rare Stamp Collection;Antique Music Box;Heritage Pocket Watch;"
                     "Monogrammed Leather Trunk;Sterling Picture Frame;Heirloom Bible Gift;Gold Christmas Ornament;"
                     "Crystal Christmas Ornament;Hand-Blown Glass Angel;Silver Baby Gift;Heirloom Cradle;"
                     "Custom Oil Portrait;Family History Book;Heirloom Recipe Book;Luxury Keepsake Chest;"
                     "Antique Map Gift;Gold-Plated Keepsake;Diamond Keepsake Pendant;Heirloom Rocking Chair;"
                     "Grandfather Clock Gift;Heirloom Lace Tablecloth;Silver Candlesticks Gift;Antique Tea Caddy;"
                     "Heritage Fountain Pen;Heirloom Watch Box;Commissioned Sculpture"),
    },
}
