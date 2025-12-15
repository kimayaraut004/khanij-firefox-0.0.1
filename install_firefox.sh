#!/bin/bash
# Offline Firefox ESR + Geckodriver installer for Ubuntu
# Run this from the folder containing the tarballs

set -e  # Exit on any error

# ---------------------------
# Step 1: Install Firefox ESR
# ---------------------------

FIREFOX_ARCHIVE="firefox-145.0.2.tar.xz"
if [ -f "./$FIREFOX_ARCHIVE" ]; then
    echo "[INFO] Extracting Firefox ESR..."
    sudo tar -xJf "$FIREFOX_ARCHIVE" -C /opt
    sudo rm -rf /opt/firefox-esr       # remove old installation if exists
    sudo mv /opt/firefox /opt/firefox-esr
    sudo ln -sf /opt/firefox-esr/firefox /usr/local/bin/firefox-esr
    echo "[INFO] Firefox ESR installed at /opt/firefox-esr"
    echo "[INFO] Symlink created: /usr/local/bin/firefox-esr"
else
    echo "[ERROR] $FIREFOX_ARCHIVE not found in current folder"
    exit 1
fi

# ---------------------------
# Step 2: Install Geckodriver
# ---------------------------

if [ -f "./geckodriver-v0.36.0-linux64.tar.gz" ]; then
    echo "[INFO] Extracting Geckodriver..."
    sudo tar -xzf geckodriver-v0.36.0-linux64.tar.gz -C /usr/local/bin
    sudo chmod +x /usr/local/bin/geckodriver
    echo "[INFO] Geckodriver installed at /usr/local/bin/geckodriver"
else
    echo "[ERROR] geckodriver-v0.36.0-linux64.tar.gz not found in current folder"
    exit 1
fi

# ---------------------------
# Step 3: Done
# ---------------------------
echo "[INFO] Installation complete!"
echo "[INFO] Use /usr/local/bin/firefox-esr as binary in Selenium"
