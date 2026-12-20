from pathlib import Path
<<<<<<< HEAD

# Chemins du projet (depuis la racine du dépôt)
PROJECT_ROOT: Path = Path(__file__).resolve().parent
DATA_DIR: Path = PROJECT_ROOT.parent / "data"
RAW_DIR: Path = DATA_DIR / "raw" / "bdg2"
INTERIM_DIR: Path = DATA_DIR / "interim"
PROCESSED_DIR: Path = DATA_DIR / "processed"

# Périmètre retenu après les notebooks 02 et 03 (ADR « choix du jeu de données »)
=======
 
# Chemins du projet (ROOT_DIR = racine du dépôt)
ROOT_DIR: Path = Path(__file__).resolve().parents[1]
DATA_DIR: Path = ROOT_DIR / "data"
RAW_DIR: Path = DATA_DIR / "raw" / "bdg2"
INTERIM_DIR: Path = DATA_DIR / "interim"
PROCESSED_DIR: Path = DATA_DIR / "processed"
MODELS_DIR: Path = ROOT_DIR / "models"
MODELE_PATH: Path = MODELS_DIR / "lightgbm.joblib"
 
# Périmètre retenu après les notebooks 02 et 03 (ADR 001)
>>>>>>> bbf6afa19700fbb493e48cad163d997d157b8164
SITE: str | None = "Fox"
SEED: int = 42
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
<<<<<<< HEAD

# Paramètres de nettoyage électricité (notebook 03)
=======
 
# Paramètres de nettoyage électricité (notebook 03, ADR 002)
>>>>>>> bbf6afa19700fbb493e48cad163d997d157b8164
ZERO_H: int = 1
FIGE_H: int = 24
FIGE_RESOLUTION_MIN: int = 100
RETIRER_ABERRANTS: bool = False
K_ABERRANTS: float = 15.0
TROU_INTERP_H: int = 3
<<<<<<< HEAD

# Paramètres de nettoyage météo (notebook 03)
=======
 
# Paramètres de nettoyage météo (notebook 03, ADR 002)
>>>>>>> bbf6afa19700fbb493e48cad163d997d157b8164
METEO_INTERP_H: int = 6
METEO_MAX_NAN: float = 40.0
METEO_SANS_INTERP: list[str] = ["windDirection"]
PLAGES_METEO: dict[str, tuple[float, float]] = {
    "airTemperature": (-60.0, 60.0),
    "dewTemperature": (-60.0, 40.0),
    "seaLvlPressure": (850.0, 1090.0),
    "windSpeed": (0.0, 60.0),
    "windDirection": (0.0, 360.0),
    "cloudCoverage": (0.0, 9.0),
    "precipDepth1HR": (0.0, 150.0),
    "precipDepth6HR": (0.0, 400.0),
}
<<<<<<< HEAD

# Paramètres de prévision / retards (notebook 04)
HEURE_PRODUCTION: int = 11
RETARDS_TESTES: list[int] = [24, 48, 72, 168, 336]
=======
 
# Paramètres de prévision J+1 (notebook 04, ADR 003)
HEURE_PRODUCTION: int = 11
RETARDS_TESTES: list[int] = [24, 48, 72, 168, 336]   # exploration (notebook 04)
RETARDS: list[int] = [24, 48, 168, 336]              # retards utilisés par les modèles
RETARDS_TOUTES_HEURES: list[int] = [48, 168, 336]    # connus pour les 24 h cibles
DATE_VALIDATION: str = "2016-10-01"                  # validation = oct.-déc. 2016
DATE_TEST: str = "2017-01-01"                        # test = 2017, utilisé une seule fois
METEO_COLS: list[str] = [
    "airTemperature",
    "cloudCoverage",
    "dewTemperature",
    "precipDepth1HR",
    "seaLvlPressure",
    "windDirection",
    "windSpeed",
]
>>>>>>> bbf6afa19700fbb493e48cad163d997d157b8164
