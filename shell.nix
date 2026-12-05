{ pkgs ? import <nixpkgs> {} }:
pkgs.mkShell {
  packages = with pkgs; [
    bash
    coreutils
    findutils
    git
    gnumake
    gnugrep
    python3
    rsync
    stow
    util-linux
  ];
}
