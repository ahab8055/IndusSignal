---
title: Home
aliases: [MOC, Index]
tags: [moc]
---

# PSX Analysis Bot — Second Brain

Vault built from `SRS.md` (Software Requirements Specification v1.0 draft) and `PRD.md` (Preliminary Design Review), both dated 2026-12-04. Root copies stay the source of truth; this vault is the linked, navigable form.

> [!abstract] One-line summary
> Daily, after PSX close, a Python pipeline turns 5 factor scores (technical, ML, news, economic, fundamental) into BUY / HOLD / SELL signals for a short and a long horizon. ==Signals only — never places orders.==

## How Claude should use this vault

> [!important] Read order for any task
> 1. This note → pick the area.
> 2. [[Project Status]] — what exists vs. what is only designed.
> 3. Module note in `30 Modules` → its requirements in `10 Requirements` → formulas in `40 Logic`.
> 4. Check [[Risks and Mitigations]] before touching labels, dates or position sizing.
> 5. Cite requirement IDs (e.g. `FR-ML-03`) in code, tests and commits.

When a decision is made or code lands, update [[Project Status]] and [[Decisions and Open Questions]] — keep the brain current.

## Map

### Overview
- [[Project Overview]] — purpose, scope, design goals
- [[Users and Environment]] — roles, OS, Python, network
- [[Constraints and Assumptions]]
- [[Glossary]]

### Requirements (SRS)
- [[Requirements Index]] — all FR / NFR by area
- [[Acceptance Criteria]] — v1.0 done definition

### Architecture (PDR)
- [[Architecture]] — pipeline diagram
- [[Module Map]] — 15 modules, inputs/outputs
- [[File Layout]]
- [[Tech Stack Decisions]]
- [[External Data Sources]]
- [[CLI]]

### Logic
- [[Signal Scoring]] · [[Confidence]] · [[ML Score]] · [[News Score]] · [[Economic Score]] · [[Fundamentals Score]]
- [[Risk and Position Sizing]] · [[Trading Costs]] · [[LLM Providers]]
- [[Storage Schema]] · [[Corporate Actions]]

### Planning
- [[Project Status]]
- [[Build Plan]] · [[Implementation Plan]] — detailed task list per phase
- [[Risks and Mitigations]]
- [[Decisions and Open Questions]]
- [[Claude Code Working Habits]]

### Dashboards
- ![[Vault Dashboard.base]]
