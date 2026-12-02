"""Settings: where the resources are, and the LSA options.

Every field can be given as an argument or as an environment variable ``TTLAB_COH_METRIX_<FIELD>`` (for example
``TTLAB_COH_METRIX_GERMANET_PATH``); ``DUUI_COH_METRIX_<FIELD>`` is read as well. Order: argument, ``TTLAB_COH_METRIX_*``,
``DUUI_COH_METRIX_*``, the file in ``data_dir`` (as written by ``ttlab-coh-metrix download``), the default.

A resource whose path is not set or does not exist is not available: its indices get no value (or a fallback record).
"""
from pathlib import Path
from typing import NamedTuple, Optional

from pydantic import AliasChoices, BaseModel, ConfigDict, Field
from pydantic_settings import BaseSettings, SettingsConfigDict

RESOURCES = Path(__file__).resolve().parent / "resources"

# file names in data_dir, as the downloader writes them
DATA_DIR_FILES = {
    "dimlex_path": "DimLex.xml",
    "dimlex_en_path": "en_dimlex.xml",
    "koeper_path": "affective_norms.txt.gz",
    "birchenough_path": "13428_2016_718_MOESM1_ESM.csv",
    "subtlex_de_path": "SUBTLEXde_SUBTLWF.csv",
    "subtlex_us_path": "SUBTLEXus74286wordstextversion.txt",
    "brysbaert_path": "brysbaert_concreteness.csv",
    "kuperman_path": "kuperman_aoa.csv",
    "mrc_en_path": "mrc_psycholinguistic_database.csv",
    "nltk_data_path": "nltk_data",
    "depedit_stan2uni_path": "stan2uni.ini",
}


class ResourceHints(NamedTuple):
    """how the error of a record without its resource names the setting: the environment variable prefix of the paths, and
    the hint for GermaNet (the DUUI component passes its own)"""
    env_prefix: str = "TTLAB_COH_METRIX_"
    germanet: str = "TTLAB_COH_METRIX_GERMANET_PATH"


def _env(name: str):
    return Field(default=None, validation_alias=AliasChoices(f"TTLAB_COH_METRIX_{name.upper()}",
                                                             f"DUUI_COH_METRIX_{name.upper()}"))


class Settings(BaseSettings):
    model_config = SettingsConfigDict(populate_by_name=True, extra="ignore", frozen=True)

    # the folder of `ttlab-coh-metrix download`: the defaults of the paths below
    data_dir: Optional[Path] = _env("data_dir")
    # GermaNet XML folder (never downloaded: each user needs their own licence)
    germanet_path: Optional[Path] = _env("germanet_path")
    dimlex_path: Optional[Path] = _env("dimlex_path")
    dimlex_en_path: Optional[Path] = _env("dimlex_en_path")
    dimlex_en_weights_path: Optional[Path] = _env("dimlex_en_weights_path")
    koeper_path: Optional[Path] = _env("koeper_path")
    birchenough_path: Optional[Path] = _env("birchenough_path")
    subtlex_de_path: Optional[Path] = _env("subtlex_de_path")
    subtlex_us_path: Optional[Path] = _env("subtlex_us_path")
    brysbaert_path: Optional[Path] = _env("brysbaert_path")
    kuperman_path: Optional[Path] = _env("kuperman_path")
    # the MRC Psycholinguistic Database (English)
    mrc_en_path: Optional[Path] = _env("mrc_en_path")
    # NLTK data folder with wordnet, omw-1.4 and cmudict; unset: NLTK's own search path
    nltk_data_path: Optional[Path] = _env("nltk_data_path")
    # DepEdit's Stanford Dependencies -> UD rules (examples/stan2uni.ini), for English input with ClearNLP labels (spaCy)
    depedit_stan2uni_path: Optional[Path] = _env("depedit_stan2uni_path")
    # Text Easability models (default: the models shipped with the package)
    easability_model_path: Optional[Path] = _env("easability_model_path")
    easability_model_path_en: Optional[Path] = _env("easability_model_path_en")
    lsa_use_truncated_svd: bool = Field(default=False, validation_alias=AliasChoices(
        "TTLAB_COH_METRIX_LSA_USE_TRUNCATED_SVD", "DUUI_COH_METRIX_LSA_USE_TRUNCATED_SVD"))
    lsa_svd_components: int = Field(default=100, validation_alias=AliasChoices(
        "TTLAB_COH_METRIX_LSA_SVD_COMPONENTS", "DUUI_COH_METRIX_LSA_SVD_COMPONENTS"))

    def resolved(self) -> "ResolvedSettings":
        """the paths the computation reads: data_dir and the package defaults filled in"""
        values = {}
        for name in DATA_DIR_FILES.keys() | {"germanet_path", "dimlex_en_weights_path", "easability_model_path",
                                             "easability_model_path_en"}:
            value = getattr(self, name)
            if value is None and self.data_dir is not None and name in DATA_DIR_FILES:
                candidate = Path(self.data_dir).expanduser() / DATA_DIR_FILES[name]
                if candidate.exists():
                    value = candidate
            values[name] = str(Path(value).expanduser()) if value is not None else None
        values["dimlex_en_weights_path"] = values["dimlex_en_weights_path"] or str(RESOURCES / "gum_weights_en.csv")
        values["easability_model_path"] = values["easability_model_path"] or str(
            RESOURCES / "easability" / "text_easability_de_refv1-ud-rr-cr5.json")
        values["easability_model_path_en"] = values["easability_model_path_en"] or str(
            RESOURCES / "easability" / "text_easability_en_refa-en-rr-gn-cr5.json")
        return ResolvedSettings(lsa_use_truncated_svd=self.lsa_use_truncated_svd,
                                lsa_svd_components=self.lsa_svd_components, **values)


class ResolvedSettings(BaseModel):
    model_config = ConfigDict(frozen=True)

    germanet_path: Optional[str]
    dimlex_path: Optional[str]
    dimlex_en_path: Optional[str]
    dimlex_en_weights_path: str
    koeper_path: Optional[str]
    birchenough_path: Optional[str]
    subtlex_de_path: Optional[str]
    subtlex_us_path: Optional[str]
    brysbaert_path: Optional[str]
    kuperman_path: Optional[str]
    mrc_en_path: Optional[str]
    nltk_data_path: Optional[str]
    depedit_stan2uni_path: Optional[str]
    easability_model_path: str
    easability_model_path_en: str
    lsa_use_truncated_svd: bool
    lsa_svd_components: int


# The computation (core) reads its resources once per process, when it is first imported (as in the DUUI component). So one
# process has one configuration: the one of the first CohMetrix; a later one with other settings is refused.
_ACTIVE: Optional[ResolvedSettings] = None


def activate(settings: Optional[Settings]) -> ResolvedSettings:
    global _ACTIVE
    resolved = (settings or Settings()).resolved()
    if _ACTIVE is None:
        _ACTIVE = resolved
    elif _ACTIVE != resolved:
        raise RuntimeError("ttlab-coh-metrix is already configured with other settings in this process; the resources are "
                           "loaded once per process (use one CohMetrix, or a new process for other settings)")
    return _ACTIVE


def active() -> ResolvedSettings:
    return _ACTIVE if _ACTIVE is not None else activate(None)
