# nix-yt-dlp-auto-referer

A Nix flake that packages yt-dlp with a fallback Referer. Some PeerTube instances
and media hosts require the video page as the HTTP Referer for requests that
would otherwise be rejected.

The wrapper checks the headers yt-dlp actually assembles, including headers
provided by the extractor and options such as <code>--referer</code>. For
HTTP and HTTPS requests with no Referer, it uses the URL being extracted or the
video page URL when downloading formats. URL credentials and fragments are
removed from the generated header. The remaining URL can be sent to media
hosts and CDNs involved in the download.

## Run

~~~sh
nix run github:JakeHPark/nix-yt-dlp-auto-referer -- https://example.com/watch/VIDEO
~~~

For a NixOS or Home Manager configuration, add the flake as an input and put
<code>inputs.nix-yt-dlp-auto-referer.packages.YOUR_SYSTEM.default</code> in your package
list. This provides the usual <code>yt-dlp</code> command and accepts its normal
arguments.

## Nixpkgs overlay

The default overlay exposes `pkgs.yt-dlp-auto-referer` using this flake's nixpkgs
pin. In a NixOS module with your flake inputs available, use:

~~~nix
{ inputs, pkgs, ... }:
{
  nixpkgs.overlays = [ inputs.nix-yt-dlp-auto-referer.overlays.default ];
  environment.systemPackages = [ pkgs.yt-dlp-auto-referer ];
}
~~~

In a standalone Home Manager configuration, add the same overlay and use
`home.packages = [ pkgs.yt-dlp-auto-referer ];`.

## Updates

Extractors can break when sites change. This flake takes yt-dlp from
<code>github:NixOS/nixpkgs/nixpkgs-unstable</code> so it can pick up fixes as
soon as they reach that branch. GitHub Actions checks the branch daily and
updates the lockfile only when the yt-dlp version changes and the package
and Referer tests pass. The lockfile makes builds reproducible. If you use
this as a flake input, run
<code>nix flake update nix-yt-dlp-auto-referer</code> in your configuration to pick up
the new pin.

The flake is licensed under [MIT](LICENSE). yt-dlp retains its
[upstream license](https://github.com/yt-dlp/yt-dlp/blob/master/LICENSE).
