# Primary owners: Carol Weeks and Joshua Hildebrand
{ pkgs ? import <nixpkgs> { } }:

pkgs.python3Packages.buildPythonApplication {
  pname = "open-world";
  version = "2.42.0";
  format = "other";
  src = ./.;

  nativeBuildInputs = [
    (pkgs.wrapGAppsHook3 or pkgs.wrapGAppsHook)
    pkgs.gobject-introspection
  ];
  buildInputs = [
    pkgs.gtk3 pkgs.at-spi2-core pkgs.gsettings-desktop-schemas
    pkgs.gst_all_1.gstreamer pkgs.gst_all_1.gst-plugins-base pkgs.gst_all_1.gst-plugins-good pkgs.gst_all_1.gst-libav pkgs.glib-networking
  ];
  propagatedBuildInputs = [ pkgs.python3Packages.pygobject3 pkgs.python3Packages.numpy ];

  dontWrapGApps = true;
  installPhase = ''
    mkdir -p $out/share/open-world/sounds
    install -Dm644 app_voices.py $out/share/open-world/app_voices.py
    install -Dm644 life_world.py $out/share/open-world/life_world.py
    install -Dm644 city_life.py $out/share/open-world/city_life.py
    install -Dm644 fun_world.py $out/share/open-world/fun_world.py
    install -Dm644 daily_life.py $out/share/open-world/daily_life.py
    install -Dm644 music_world.py $out/share/open-world/music_world.py
    install -Dm644 family_work.py $out/share/open-world/family_work.py
    install -Dm644 home_life.py $out/share/open-world/home_life.py
    install -Dm644 home_buying.py $out/share/open-world/home_buying.py
    install -Dm644 elevators.py $out/share/open-world/elevators.py
    install -Dm644 door_visitors.py $out/share/open-world/door_visitors.py
    install -Dm644 bots.py $out/share/open-world/bots.py
    install -Dm644 ai_garage.py $out/share/open-world/ai_garage.py
    install -Dm644 ai_missions.py $out/share/open-world/ai_missions.py
    install -Dm644 self_voice.py $out/share/open-world/self_voice.py
    install -Dm644 touch_gestures.py $out/share/open-world/touch_gestures.py
    install -Dm644 mall_world.py $out/share/open-world/mall_world.py
    install -Dm644 mall_catalog.py $out/share/open-world/mall_catalog.py
    install -Dm644 christmas.py $out/share/open-world/christmas.py
    install -Dm644 holidays.py $out/share/open-world/holidays.py
    install -Dm644 world_more.py $out/share/open-world/world_more.py
    install -Dm644 greetings.py $out/share/open-world/greetings.py
    install -Dm644 greetings_data.py $out/share/open-world/greetings_data.py
    install -Dm644 rides_food.py $out/share/open-world/rides_food.py
    install -Dm644 market.py $out/share/open-world/market.py
    install -Dm644 gas_station.py $out/share/open-world/gas_station.py
    install -Dm644 vape_shop.py $out/share/open-world/vape_shop.py
    install -Dm644 goals_story.py $out/share/open-world/goals_story.py
    install -Dm644 home_visits.py $out/share/open-world/home_visits.py
    install -Dm644 crafts.py $out/share/open-world/crafts.py
    install -Dm644 bowling.py $out/share/open-world/bowling.py
    install -Dm644 cafe_market.py $out/share/open-world/cafe_market.py
    install -Dm644 cleaning_jobs.py $out/share/open-world/cleaning_jobs.py
    install -Dm644 shop_jobs.py $out/share/open-world/shop_jobs.py
    install -Dm644 ow_net.py $out/share/open-world/ow_net.py
    install -Dm644 ow_apps.py $out/share/open-world/ow_apps.py
    install -Dm755 ow_server.py $out/bin/open-world-server
    install -Dm644 ow_server.py $out/share/open-world/ow_server.py
    install -Dm755 open_world.py $out/bin/open-world
    install -Dm644 open-world.desktop $out/share/applications/open-world.desktop
    cp -r sounds/. $out/share/open-world/sounds/
  '';
  preFixup = ''
    makeWrapperArgs+=("''${gappsWrapperArgs[@]}" --prefix PYTHONPATH : $out/share/open-world --prefix PATH : ${pkgs.lib.makeBinPath [ pkgs.espeak-ng pkgs.procps ]})
  '';

  meta = {
    description = "Open World: accessible driving, apartment rent, jobs, bank account, phones, homes, jail, courthouse, and life game";
    license = pkgs.lib.licenses.agpl3Plus;
    mainProgram = "open-world";
  };
}
