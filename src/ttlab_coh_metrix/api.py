"""The public entry point: CohMetrix(settings).analyze(document)."""
from typing import TYPE_CHECKING, Any, Dict, Iterable, List, Mapping, Optional, Union

from . import config
from .config import ResourceHints, Settings

if TYPE_CHECKING:   # for the annotations only: importing records loads the resources
    from . import records


def _names(value: Union[None, str, Iterable[str]]) -> Optional[str]:
    if value is None or isinstance(value, str):
        return value
    return ",".join(value)


class CohMetrix:
    """Computes the Coh-Metrix indices of documents.

    The resources are loaded when the first CohMetrix of a process is created; a process has one configuration (a second
    CohMetrix with other settings raises RuntimeError).

    >>> cm = CohMetrix(Settings(data_dir="~/coh-metrix-data"))
    >>> records = cm.analyze(document)            # the input JSON as a dict
    """

    def __init__(self, settings: Optional[Settings] = None, **kwargs: Any):
        if settings is not None and kwargs:
            raise TypeError("pass either a Settings object or keyword arguments, not both")
        self.settings = settings if settings is not None else Settings(**kwargs)
        config.activate(self.settings)
        from . import records           # loads the core and its resources (once per process)
        self._records = records

    @property
    def supported_languages(self) -> List[str]:
        return list(self._records.core.SUPPORTED_LANGS)

    def analyze(self, document: Union[Mapping[str, Any], "records.TextImagerRequest"], *,
                include: Union[None, str, Iterable[str]] = None, exclude: Union[None, str, Iterable[str]] = None,
                all_records: Optional[bool] = None,
                hints: Optional[ResourceHints] = None) -> List["records.Index"]:
        """The records of one document: every selected index with its value or error.

        document: the input JSON (a dict, or records.TextImagerRequest). include / exclude: index names (groups, label_v3,
        label_ttlab or label_ttlab prefixes ending in *), as a list or a comma-separated string; given here, they replace
        the document's include_indices / exclude_indices. all_records: also output the fallbacks next to their main record.
        Raises UnsupportedInput (language, UD version 1) and InvalidParameter (errors.py)."""
        r = self._records
        request = document if isinstance(document, r.TextImagerRequest) else r.TextImagerRequest(**document)
        update: Dict[str, Any] = {}
        if include is not None:
            update["include_indices"] = _names(include)
        if exclude is not None:
            update["exclude_indices"] = _names(exclude)
        if all_records is not None:
            update["all_records"] = "true" if all_records else "false"
        if update:
            request = request.model_copy(update=update)
        return r.process(request, hints if hints is not None else ResourceHints())

    def catalog(self) -> List[Dict[str, Any]]:
        """every record (indices, fallbacks, variants): labels per language, kind, comparability, version"""
        return self._records.catalog()

    def versions(self, language: str) -> Dict[str, Any]:
        """what the values depend on beyond the input: code hashes, LSA settings, Text Easability model, resources found"""
        return self._records.core.versions_record(language)
