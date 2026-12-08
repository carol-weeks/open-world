{ pkgs ? import <nixpkgs> { } }:

pkgs.python3Packages.buildPythonApplication {
  pname = "open-world";
  version = "2.2.0";
  format = "other";
  src = ./.;

  nativeBuildInputs = [
    (pkgs.wrapGAppsHook3 or pkgs.wrapGAppsHook)
    pkgs.gobject-introspection
  ];
  buildInputs = [
    pkgs.gtk3 pkgs.at-spi2-core pkgs.gsettings-desktop-schemas
    pkgs.gst_all_1.gstreamer pkgs.gst_all_1.gst-plugins-base pkgs.gst_all_1.gst-plugins-good
  ];
  propagatedBuildInputs = [ pkgs.python3Packages.pygobject3 ];

  dontWrapGApps = true;
  installPhase = ''
    install -Dm644 app_voices.py $out/${pkgs.python3.sitePackages}/app_voices.py
    install -Dm755 open_world.py $out/bin/open-world
    ln -s open-world $out/bin/open-road-trucker
    install -Dm644 open-world.desktop $out/share/applications/open-world.desktop
    mkdir -p $out/share/open-world/sounds
    cp -r sounds/. $out/share/open-world/sounds/
  '';
  preFixup = ''
    makeWrapperArgs+=("''${gappsWrapperArgs[@]}" --prefix PATH : ${pkgs.lib.makeBinPath [ pkgs.espeak-ng pkgs.procps ]})
  '';

  meta = {
    description = "Open World: accessible driving, apartment rent, jobs, bank account, phones, homes, jail, courthouse, and life game";
    license = pkgs.lib.licenses.agpl3Plus;
    mainProgram = "open-world";
  };
}
