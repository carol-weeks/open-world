# Open World

An accessible open-world driving and life game for Linux (NixOS) written in Python and GTK3 (originally Open Road Trucker).
Start with $1,000 cash, rent your Starter Apartment ($350), get hired at a job on the Job Board before opening a Municipal Bank Account, buy in-game flip phones and smartphones to call/text/use mobile banking, unlock and lock your door before heading out, drive trucks, Chevy Camaro, Ford F-150, and Corvette Stingray, pass slower traffic cleanly, break into, hotwire, and steal street vehicles, face police chases with handcuffs, serve time or pay bail in Jail, stand trial before a judge in the Courthouse, buy two houses, furnish them from the Store (couch, TV, computer), smoke and drink, make friends, buy a marriage license, and get married to in-game players.

Made for **blind and sighted players**:

- Every control is on the keyboard.
- A live engine sound rises with your speed and clunks when it changes gear.
- Parking-sensor beeps warn about traffic ahead. They get faster and higher as you get closer.
- Knocks on the left or right speaker mean a car is beside you.
- Spoken alerts (espeak-ng) for road signs, speed cameras, fuel stations, roadworks and the depot.
  Every message also goes to a status line that screen readers such as Orca can read.
- Number keys 1–7 tell you your speed, fuel, distance, traffic, time, the next sign, and damage and money.
- Auto brake assist, large text and high contrast options.

## Features

- 10 towns and 12 cargo types. Some cargo is fragile or hazardous, and some needs a bigger truck.
- 4 trucks to buy, plus engine, fuel tank and eco upgrades.
- Speed zones, speed cameras and fines, roadworks with lane closures, rain and night driving.
- Fuel stations on the road, roadside rescue if you run dry, damage and repairs.
- On-time bonuses, late penalties, a career stats page and a map.
- Sound effects: engine, gear changes, indicators, horn, air brakes, crashes, camera flash,
  low-fuel alarm, refuelling, signs ahead, and a delivery tune.

## Keys while driving

| Key | Action |
|-----|--------|
| Up / Down | target speed +5 / −5 km/h |
| Page Up / Page Down | target speed +20 / −20 |
| Space | air-brake to a stop |
| Left / Right | change lane |
| H | horn (slow cars may move over) |
| O | get in or out of the cab when stopped (Arrow keys outside walk around the truck) |
| X | pass slow vehicle ahead cleanly |
| G / T | outside: break into parked vehicle / hotwire and steal it |
| K / B / C | smoke / drink / check wanted level and handcuffs |
| R | refuel at a fuel station (right lane, 40 km/h or less) |
| 1–7 | speed, fuel, distance, traffic around you, time left, next sign, damage and money |
| 8 | list all keys |
| F | where you are going |
| M / E / V | sound effects, engine sound, voice on or off |
| S | save |
| P or Esc | pause |
| F1 | help, F6 focus the road |
| Alt+D/J/G/L/O/E/F/I/U/M/S/T/H | Drive, Jobs, Garage, School, Home, Store, Friends, Jail, Courthouse, Map, Stats, Settings, Help |

## Build and run on NixOS

```sh
nix-build              # builds ./result/bin/open-road-trucker
./result/bin/open-road-trucker
```

Or for development: `nix-shell --run "python3 open_road_trucker.py"`.

Your saved game is in `~/.local/share/open-road-trucker/save.json`.

## Android phone app

The `mobile` folder has the game for Android phones:

- `mobile/www`: the game in HTML and JavaScript (rules in `logic.js`, sounds in `sounds.js`, screens in `game.js`).
- `mobile/android`: a small Android app that shows the game. It uses the phone's own
  text-to-speech voice, sends messages to **TalkBack**, keeps the screen on while you drive,
  and lets the Back button pause the game.

On the phone you drive with big buttons that never move, laid out like a keypad:

| | | |
|---|---|---|
| Left lane | Faster | Right lane |
| Horn | Brake | Fuel stop |
| Ahead? | Slower | Traffic? |

Below them are Speed, Fuel, Distance, Time, Damage and money, Pause and Abandon buttons.
Sighted players can also swipe on the road. The phone vibrates for crashes, very close
traffic, lane changes and warnings. A Bluetooth keyboard uses the same keys as the desktop game.

Build the APK (the first build downloads the Android SDK):

```sh
cd mobile/android && nix-shell sdk.nix --run ./build.sh   # makes build/OpenRoadTrucker.apk
```

The signing key `release.keystore` is made on the first build and is not in git. Keep it safe,
because phones only accept updates signed with the same key. Ready-made APKs are on the
GitHub Releases page.

## License

Copyright (C) 2026 carol.
This program is free software: you can redistribute it and/or modify it under the terms of the
GNU Affero General Public License version 3 or later. See [LICENSE](LICENSE).

## Voices

The desktop app can speak with any English voice in Speech Dispatcher (such as OpenEVV and RHVoice) or
with classic eSpeak. Choose one in the "Voice for all my apps" list. Your choice works in all the apps.
