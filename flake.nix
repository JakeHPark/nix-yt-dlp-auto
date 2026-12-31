{
  description = "yt-dlp from nixpkgs-unstable with an automatic Referer fallback";

  inputs.nixpkgs.url = "github:NixOS/nixpkgs/nixpkgs-unstable";

  outputs =
    { nixpkgs, ... }:
    let
      systems = [
        "x86_64-linux"
        "aarch64-linux"
        "x86_64-darwin"
        "aarch64-darwin"
      ];
      forSystems = nixpkgs.lib.genAttrs systems;
      packageFor =
        system:
        nixpkgs.legacyPackages.${system}.yt-dlp.overridePythonAttrs (old: {
          patches = (old.patches or [ ]) ++ [ ./auto-referer.patch ];
        });
    in
    {
      overlays.default = _final: prev: {
        yt-dlp-auto-referer = packageFor prev.stdenv.hostPlatform.system;
      };

      packages = forSystems (system: {
        default = packageFor system;
        yt-dlp-auto-referer = packageFor system;
      });
      checks = forSystems (
        system:
        let
          pkgs = nixpkgs.legacyPackages.${system};
          yt-dlp-auto-referer = packageFor system;
        in
        {
          referer = pkgs.runCommand "yt-dlp-auto-referer-test" { nativeBuildInputs = [ pkgs.python3 ]; } ''
            python ${./tests/referer.py} ${yt-dlp-auto-referer}/bin/yt-dlp
            touch "$out"
          '';
        }
      );
    };
}
