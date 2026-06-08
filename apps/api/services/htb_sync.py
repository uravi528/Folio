"""
htb_sync.py

Syncs HackTheBox and TryHackMe achievements into folio's achievement table.
Achievements are auto-imported to the project vault when relevant.

HTB API docs: https://www.hackthebox.com/api/v4 (requires HTB account + API key)
THM: profile scraping from public profile pages (no official API)
"""

import httpx
import re
from datetime import datetime
from typing import Optional
from supabase import Client


# ── HackTheBox ─────────────────────────────────────────────────────────────────

class HTBSync:
    BASE = "https://www.hackthebox.com/api/v4"

    def __init__(self, api_key: str):
        self.headers = {
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
        }

    async def get_profile(self) -> dict:
        async with httpx.AsyncClient(timeout=10) as client:
            r = await client.get(f"{self.BASE}/user/info", headers=self.headers)
            r.raise_for_status()
            return r.json().get("info", {})

    async def get_user_activity(self, user_id: int) -> list[dict]:
        """Fetch recent machine pwns and challenge solves."""
        async with httpx.AsyncClient(timeout=10) as client:
            r = await client.get(
                f"{self.BASE}/profile/activity/{user_id}",
                headers=self.headers,
            )
            r.raise_for_status()
            return r.json().get("profile", {}).get("activity", [])

    async def get_achievements(self, user_id: int) -> list[dict]:
        async with httpx.AsyncClient(timeout=10) as client:
            r = await client.get(
                f"{self.BASE}/profile/achievements/graph/{user_id}",
                headers=self.headers,
            )
            r.raise_for_status()
            return r.json().get("data", [])

    def parse_activity_to_achievements(self, activity: list[dict]) -> list[dict]:
        """Convert raw HTB activity into folio achievement records."""
        parsed = []
        for item in activity:
            item_type = item.get("object_type", "")

            if item_type == "machine":
                parsed.append({
                    "source": "hackthebox",
                    "title": f"Pwned: \"{item.get('name', 'Unknown')}\" ({item.get('difficulty', '')} {item.get('os', '')})",
                    "description": f"Root/user flags captured on HackTheBox machine.",
                    "achieved_at": item.get("created_at", "")[:10] if item.get("created_at") else None,
                    "metadata": {
                        "machine_id": item.get("id"),
                        "machine_name": item.get("name"),
                        "difficulty": item.get("difficulty"),
                        "os": item.get("os"),
                        "type": "machine_pwn",
                    },
                })
            elif item_type == "challenge":
                parsed.append({
                    "source": "hackthebox",
                    "title": f"Solved challenge: \"{item.get('name', 'Unknown')}\"",
                    "description": f"Category: {item.get('category_name', 'Unknown')}",
                    "achieved_at": item.get("created_at", "")[:10] if item.get("created_at") else None,
                    "metadata": {
                        "challenge_id": item.get("id"),
                        "challenge_name": item.get("name"),
                        "category": item.get("category_name"),
                        "type": "challenge_solve",
                    },
                })

        return parsed


# ── TryHackMe ──────────────────────────────────────────────────────────────────

class THMSync:
    """
    TryHackMe doesn't have an official public API.
    We fetch the public profile page and parse structured data.
    Only works for public profiles.
    """
    BASE = "https://tryhackme.com"

    async def get_public_profile(self, username: str) -> dict:
        url = f"{self.BASE}/api/user/{username}"
        async with httpx.AsyncClient(timeout=10) as client:
            try:
                r = await client.get(url)
                r.raise_for_status()
                return r.json()
            except Exception:
                return {}

    async def get_completed_rooms(self, username: str) -> list[dict]:
        url = f"{self.BASE}/api/no-auth/user-badges/{username}"
        async with httpx.AsyncClient(timeout=10) as client:
            try:
                r = await client.get(url)
                r.raise_for_status()
                data = r.json()
                return data.get("badges", [])
            except Exception:
                return []

    def parse_to_achievements(self, profile: dict, badges: list[dict]) -> list[dict]:
        parsed = []
        for badge in badges:
            parsed.append({
                "source": "tryhackme",
                "title": f"Earned badge: {badge.get('name', 'Unknown')}",
                "description": badge.get("description", ""),
                "achieved_at": badge.get("date", "")[:10] if badge.get("date") else None,
                "metadata": {
                    "badge_id": badge.get("id"),
                    "badge_name": badge.get("name"),
                    "type": "badge",
                },
            })
        return parsed


# ── Orchestrator ───────────────────────────────────────────────────────────────

class AchievementSyncer:
    def __init__(self, db: Client):
        self.db = db

    async def sync_htb(self, user_id: str, htb_api_key: str):
        """Full HTB sync for a user. Upserts new achievements, skips existing."""
        htb = HTBSync(api_key=htb_api_key)

        try:
            profile = await htb.get_profile()
            htb_user_id = profile.get("id")
            if not htb_user_id:
                return {"error": "Could not fetch HTB profile"}

            activity = await htb.get_user_activity(htb_user_id)
            achievements = htb.parse_activity_to_achievements(activity)

            inserted = 0
            for ach in achievements:
                # Check if already synced (by source + metadata combo)
                existing = (
                    self.db.table("achievements")
                    .select("id")
                    .eq("user_id", user_id)
                    .eq("source", "hackthebox")
                    .eq("title", ach["title"])
                    .execute()
                )
                if not existing.data:
                    self.db.table("achievements").insert({
                        "user_id": user_id,
                        **ach,
                    }).execute()
                    inserted += 1

            # Update profile with HTB stats
            self.db.table("profiles").update({
                "htb_username": profile.get("name"),
            }).eq("id", user_id).execute()

            return {
                "synced": inserted,
                "rank": profile.get("rank", {}).get("name"),
                "global_rank": profile.get("ranking"),
            }

        except Exception as e:
            return {"error": str(e)}

    async def sync_thm(self, user_id: str, thm_username: str):
        """Full TryHackMe sync for a user."""
        thm = THMSync()

        try:
            profile = await thm.get_public_profile(thm_username)
            badges = await thm.get_completed_rooms(thm_username)
            achievements = thm.parse_to_achievements(profile, badges)

            inserted = 0
            for ach in achievements:
                existing = (
                    self.db.table("achievements")
                    .select("id")
                    .eq("user_id", user_id)
                    .eq("source", "tryhackme")
                    .eq("title", ach["title"])
                    .execute()
                )
                if not existing.data:
                    self.db.table("achievements").insert({
                        "user_id": user_id,
                        **ach,
                    }).execute()
                    inserted += 1

            return {"synced": inserted}

        except Exception as e:
            return {"error": str(e)}
