# ROVER1 security notes

A home-network learning prototype, so the threat model is small. This page records what is exposed, what
protects it, and what would change before using the design anywhere less friendly.

## What is exposed

| Surface | Exposure | Protection today |
|---|---|---|
| Bluetooth LE link (BT16) | Anyone within ~10 m can connect while no other client is connected. The module has no pairing or PIN | One client at a time; the operator stays connected while driving. Link-loss watchdog stops the rover 3 s after the operator's link goes quiet |
| Line protocol | Any connected client can send commands | Firmware accepts only known commands, clamps every value to its range, truncates long input, and refuses forward motion inside 15 cm whatever the source |
| Page server and helper (Pi, port 8088) | Plain HTTP on the home network, no login | Home network only (not forwarded to the internet). The helper only returns text plans; it cannot drive the rover, because only the phone holds the Bluetooth link |
| Offline model | Runs on a local computer; prompts never leave the home network | Model output is parsed, whitelisted and clamped before the phone sees it (`pi/robo_llm.py`) |
| Camera page and pictures (optional) | Pictures cross the home network over plain HTTP to the Pi, then to the model computer | Home network only. The newest frame is held in memory and replaced; pictures are never written to disk. The test log keeps text only (what was seen, no images). The camera can only veto a forward step, never drive |
| Chrome flag | "Insecure origins treated as secure" is needed for Web Bluetooth over plain HTTP | Set for the Pi's single address only |

## Secrets

The repository contains no keys, tokens or passwords. Local settings (the model computer's address) live in
`pi/robocar.env`, which is ignored by git; `pi/robocar.env.example` shows the format.

## Known gaps

| Gap | Risk | What would fix it |
|---|---|---|
| No Bluetooth pairing | Someone nearby could connect when the operator is not connected, and drive the rover | A module with pairing, or an on-board computer with an allow-list |
| No HTTPS or login on the page server | Anyone on the home network can load the page and use the helper | HTTPS with a local certificate, and a simple token |
| Prompt injection through the plain-English box | A crafted request could ask for unexpected actions | Already bounded: the whitelist, value clamps and firmware reflexes apply to every plan; the plan is shown before it runs |

## Principle

Safety does not depend on the network or the model behaving: the checks that matter (forward refusal,
watchdog, value ranges) run on the rover itself.
