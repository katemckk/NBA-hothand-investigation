"""Explicit player-season configurations; keep data and results isolated."""
from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
ARCHIVE_COMMIT = "177d073e3e54b369c2f9d3b94a23e6af52a41b5d"


@dataclass(frozen=True)
class Season:
    key: str
    player: str
    player_id: int
    season: str
    end_year: int
    start_date: str
    end_date: str
    attempts: int
    makes: int
    games: int
    three_attempts: int
    three_makes: int
    totals_url: str
    selection_note: str
    context_url: str
    legacy_paths: bool = False

    @property
    def label(self):
        return f"{self.player} · {self.season}"

    @property
    def archive_name(self):
        return f"NBA_{self.end_year}_Shots.csv"

    @property
    def source_url(self):
        return f"https://raw.githubusercontent.com/DomSamangy/NBA_Shots_04_25/{ARCHIVE_COMMIT}/{self.archive_name}.zip"

    @property
    def processed_dir(self):
        base = ROOT / "data/processed"
        return base if self.legacy_paths else base / self.key

    @property
    def shots_path(self):
        return self.processed_dir / ("curry_2023_24.csv" if self.legacy_paths else "shots.csv")

    @property
    def analysis_path(self):
        return self.processed_dir / "analysis_shots.csv"

    @property
    def provenance_path(self):
        return ROOT / "data" / ("provenance.json" if self.legacy_paths else f"provenance_{self.key}.json")

    @property
    def report_dir(self):
        base = ROOT / "reports"
        return base if self.legacy_paths else base / self.key

    @property
    def expected_totals(self):
        return {field: getattr(self, field) for field in
                ("attempts", "makes", "games", "three_attempts", "three_makes")}


CURRY = Season(
    "curry-2023-24", "Stephen Curry", 201939, "2023-24", 2024,
    "2023-10-24", "2024-04-14", 1445, 650, 74, 876, 357,
    "https://www.basketball-reference.com/players/c/curryst01.html",
    "Original case study, selected before running the streak analysis.",
    "https://www.basketball-reference.com/players/c/curryst01.html", True,
)
KLAY = Season(
    "klay-2016-17", "Klay Thompson", 202691, "2016-17", 2017,
    "2016-10-25", "2017-04-12", 1376, 644, 78, 647, 268,
    "https://www.basketball-reference.com/players/t/thompkl01.html",
    "Selected for his famous 60-point game on December 5, 2016, before testing this season. "
    "This is an exploratory follow-up; an exceptional game does not establish season-long shot dependence.",
    "https://www.nba.com/warriors/closer-look-klay-goes-60",
)
SEASONS = {case.key: case for case in (CURRY, KLAY)}
