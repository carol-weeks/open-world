# Primary owners: Carol Weeks and Joshua Hildebrand
# 2.32.0: run the central Open World server on a NixOS computer that the internet can reach.
#
#   imports = [ /path/to/open-world/nixos-module.nix ];
#   services.open-world-server = {
#     enable = true;
#     name = "Open World";
#     address = "https://openworld.example.com";
#     openFirewall = true;          # or put it behind nginx with HTTPS (see README.md)
#   };
#
# Copyright (C) 2026 Carol and Josh (jhdrummer3). AGPL-3.0-or-later.
{ config, lib, pkgs, ... }:
let
  cfg = config.services.open-world-server;
in {
  options.services.open-world-server = {
    enable = lib.mkEnableOption "the Open World server";
    package = lib.mkOption {
      type = lib.types.package;
      default = import ./default.nix { inherit pkgs; };
      description = "The Open World package.";
    };
    port = lib.mkOption { type = lib.types.port; default = 8475; description = "Port players connect to."; };
    host = lib.mkOption { type = lib.types.str; default = "0.0.0.0";
      description = "Address to listen on. Use 127.0.0.1 behind nginx."; };
    name = lib.mkOption { type = lib.types.str; default = "Open World"; description = "The server's name."; };
    address = lib.mkOption { type = lib.types.nullOr lib.types.str; default = null;
      description = "The address players type, shown on the web page."; };
    appFolders = lib.mkOption { type = lib.types.listOf lib.types.path; default = [ ];
      description = "Web apps (folders with an index.html) to host too."; };
    behindProxy = lib.mkOption { type = lib.types.bool; default = false;
      description = "nginx or another web server on this computer passes players on."; };
    openFirewall = lib.mkOption { type = lib.types.bool; default = false; description = "Open the port."; };
  };

  config = lib.mkIf cfg.enable {
    systemd.services.open-world-server = {
      description = "Open World server";
      wantedBy = [ "multi-user.target" ];
      after = [ "network.target" ];
      serviceConfig = {
        ExecStart = lib.escapeShellArgs ([ "${cfg.package}/bin/open-world-server"
          "--host" cfg.host "--port" (toString cfg.port) "--name" cfg.name
          "--data" "/var/lib/open-world-server" "--quiet" ]
          ++ lib.optionals (cfg.address != null) [ "--address" cfg.address ]
          ++ lib.optional cfg.behindProxy "--behind-proxy"
          ++ lib.concatMap (f: [ "--app" (toString f) ]) cfg.appFolders);
        DynamicUser = true;
        StateDirectory = "open-world-server";
        Restart = "on-failure";
        NoNewPrivileges = true;
        ProtectSystem = "strict";
        ProtectHome = true;
        PrivateTmp = true;
      };
    };
    networking.firewall.allowedTCPPorts = lib.mkIf cfg.openFirewall [ cfg.port ];
  };
}
