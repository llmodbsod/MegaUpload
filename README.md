# 🐇 MegaUpload  
### Creative Automation & Flash Orchestration Tool

**MegaUpload** is a creative automation tool designed to configure, flash, and monitor multiple Arduino and ESP devices for digital art installations, exhibitions, and experimental systems.

**MegaUpload** est un outil d’automatisation créative permettant de configurer, flasher et surveiller plusieurs cartes Arduino et ESP dans le cadre d’installations artistiques numériques.

---

## Manifesto

### 🇬🇧 English

Creative installations often rely on dozens of microcontrollers.  
Yet most existing tools are designed for single-board development, not for systems, ensembles, or performances.

MegaUpload was created from a simple need:  
**regaining control over complexity without hiding it**.

Firmware updates, automation, and hardware orchestration are treated as part of the creative process, not as a technical burden.


---

### 🇫🇷 Français

Les installations créatives reposent souvent sur des dizaines de microcontrôleurs.  
Pourtant, la majorité des outils sont pensés pour une seule carte à la fois, pas pour des systèmes complets.

MegaUpload est né d’un besoin simple :  
**reprendre le contrôle sur la complexité sans la masquer**.

Il considère la gestion du firmware et de l’automatisation comme faisant partie intégrante du processus artistique.

---
### REMINDER

I'm not a developer nor an engineer but only a creative one. Feel free to educate me on the possible mistakes integrated. Thank you __! :^) 

---

## Key Features / Fonctionnalités clés

- Flash Arduino (série) et ESP (série + OTA)
- Configuration par sketch avec **plusieurs profils nommés**
- Assistant de configuration interactif (CLI)
- **Bunnyhop** : cycles de flash automatiques (séquentiel ou aléatoire)
- **WebNodes** : interface web visuelle (inspirée de Node-RED)
- Statut en temps réel, logs, compte à rebours
- Activation / désactivation des cartes à la volée
- **PANIC mode** : arrêt global immédiat
- **Dry-run mode** : simulation sans hardware

---

## Installation

```bash
git clone https://github.com/yourname/megaupload.git
cd megaupload
pip install -e .

megaupload --help

---

## Prerequisites / Prérequis

Software

⦁  Python ≥ 3.9
⦁  pip
⦁  arduino-cli (dans le PATH)
⦁  esptool (pour ESP)
⦁  espota.py si OTA utilisé

Hardware

⦁  Arduino (Uno, Nano, etc.)
⦁  ESP32 / ESP8266
⦁  Accès USB aux ports série

System

⦁  Linux recommandé
⦁  macOS possible
⦁  Windows non testé
⦁  L’utilisateur doit appartenir au groupe dialout

---

## Project Structure / Structure du projet

megaupload/
├─ cli.py              # Main CLI
├─ config.py           # Config & profiles
├─ bunnyhop.py         # Bunnyhop engine
├─ webnodes.py         # Web UI 
├─ arduino.py          # Arduino flashing
├─ esp.py              # ESP flashing (serial / OTA)
├─ scheduler.py        # Flash scheduler
├─ events.py           # Flash events log
├─ control.py          # PANIC & board enable/disable
├─ static/
│  ├─ bunny_idle.png   
│  └─ bunny_jump.png   
sketches/
├─ arduino/
│  └─ blink/
└─ esp/
   └─ ota_demo/

---

## Core Concepts / Concepts clés

Sketch
Projet firmware (Arduino ou ESP)

Profile
Configuration nommée (ex: test, real, exhibition)

Board
Un microcontrôleur individuel

Bunnyhop
Système d’automatisation des cycles de flash

---

## Available Commands / Commandes disponibles

List sketches/lister les sketchs 
```bash
megaupload list

Configure a sketch/Configurer un sketch 
```bash
megaupload config arduino blink

Configuration :

-Profiles/profils 
-Number of boards/nombre de cartes
-Ports FQBN, Wi-Fi, OTA
-Parameters/paramètres Bunnyhop (mode, intervalle, cycles)

---
##Profile Management / Gestion des profils

Lister les profils :
```bash
megaupload config-profiles arduino blink


Activer un profil :
```bash
megaupload config-use arduino blink real


Supprimer un profil :
```bash
megaupload config-delete arduino blink old_profile

---
### Manual Flash / Flash manuel

Arduino :
```bash
megaupload flash-arduino blink


ESP (serial) :
```bash
megaupload flash-esp-serial test_serial


ESP (OTA) :
```bash
megaupload flash-esp-ota ota_demo

---
## Bunnyhop (Automated Flash Cycles)
```bash
megaupload bunnyhop arduino blink --profile real


Options :

--mode sequential | random
--every <seconds>
--count <cycles>
--dry-run

---

## Web Interface (WebNodes)
http://127.0.0.1:5050


Fonctionnalités :

visualisation en nodes
état temps réel des cartes
logs par carte
lignes série / OTA
contrôle interactif
indicateur visuel d’activité (lapin)

---
## PANIC Mode

Activer :
```bash
megaupload panic


Désactiver :
```bash
megaupload panic --off


Effet :

arrêt immédiat de Bunnyhop
blocage des nouveaux flashs
visible dans l’interface web

---
## Project Status 

Active development
Artist-driven
Experimental-friendly
Not intended for industrial firmware deployment
