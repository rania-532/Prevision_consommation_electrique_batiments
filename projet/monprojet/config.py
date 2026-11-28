"""Chemins et paramètres du projet."""
from dataclasses import dataclass
from pathlib import Path
 
RACINE = Path(__file__).resolve().parents[1]
DATA = RACINE / "data"
RAW = DATA / "raw" / "bdg2"
INTERIM = DATA / "interim"
PROCESSED = DATA / "processed"
FICHIER_JEU = PROCESSED / "bdg2_elec_clean.parquet"
 
GRAINE = 42
HEURES_2_ANS = 17_544
HEURE_PRODUCTION = 11  # hypothèse de travail : prévision produite à 11 h pour le lendemain
 
# À renseigner après les notebooks 02 et 03 (voir l'ADR « choix du jeu de données »)
SITE: str | None = "Fox"
BATIMENTS: list[str] = [
    "Fox_assembly_Carlos",
    "Fox_assembly_Kathie",
    "Fox_assembly_Lakeisha",
    "Fox_education_Andre",
    "Fox_education_Charles",
    "Fox_education_Jaclyn",
    "Fox_education_Kendrick",
    "Fox_education_Lesley",
    "Fox_education_Melinda",
    "Fox_education_Miguelina",
    "Fox_lodging_Helen",
    "Fox_lodging_Jina",
    "Fox_lodging_Stephen",
    "Fox_office_Berniece",
    "Fox_office_Brandy",
    "Fox_office_Margarita",
    "Fox_office_Rowena",
    "Fox_office_Zachary",
    "Fox_public_Lauren",
    "Fox_public_Martin",
]
 
 
@dataclass(frozen=True)
class Selection:
    max_nan_pct: float = 10.0
    max_trou_h: int = 24 * 14
    max_zeros_pct: float = 10.0
    min_par_usage: int = 2
    min_candidats_usage: int = 5
    n_batiments: int = 20
 
 
@dataclass(frozen=True)
class Seuils:
    zero_h: int = 24          # zéros consécutifs -> NaN
    fige_h: int = 6           # même valeur consécutive -> NaN
    k: float = 6.0            # multiple de l'échelle robuste (MAD) pour les aberrants
    trou_interp_h: int = 3    # trous <= 3 h interpolés (et marqués)
    meteo_interp_h: int = 6   # trous de météo <= 6 h interpolés
    meteo_max_nan: float = 40.0  # % de NaN au-delà duquel une variable météo est écartée
 
 
# Plages plausibles de la météo (provisoires) : une valeur hors plage devient NaN
PLAGES_METEO = {
    "airTemperature": (-60, 60), "dewTemperature": (-60, 40), "seaLvlPressure": (850, 1090),
    "windSpeed": (0, 60), "windDirection": (0, 360), "cloudCoverage": (0, 9),
    "precipDepth1HR": (0, 150), "precipDepth6HR": (0, 400),
}
 
SELECTION = Selection()
SEUILS = Seuils()
