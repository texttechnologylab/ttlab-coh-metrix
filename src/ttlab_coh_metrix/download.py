"""Download the resources that the library reads but does not ship, into one folder (Settings(data_dir=...)).

Each source is pinned (commit or file) and checked against its SHA-256; a different file is an error. Converted files (xlsx to
csv) are written in place of the source. Every file written, or already in the folder, is checked against the SHA-256 of the
expected file (file_sha256); a file that differs is an error (--force downloads it again). sources.json in the folder records
the source and checksums of every file. The NLTK data (WordNet 3.0, Open Multilingual Wordnet 1.4, CMU Pronouncing
Dictionary) is fetched with NLTK's own downloader into the subfolder nltk_data; it is neither pinned nor checksummed here.

Not downloaded: GermaNet (each user needs their own licence; Settings(germanet_path=...)).
The resources come with their own terms of use; using them is your responsibility (see the references below).

  ttlab-coh-metrix download <folder> [--force] [--no-nltk]
"""
import csv
import datetime
import hashlib
import io
import json
import urllib.request
import zipfile
from pathlib import Path

USER_AGENT = "ttlab-coh-metrix downloader (https://github.com/texttechnologylab/ttlab-coh-metrix)"
NLTK_PACKAGES = ("wordnet", "omw-1.4", "cmudict")

# name: file name in the folder; url and sha256: the source as downloaded; file_sha256: the file written; convert: how the file is made from it ("copy",
# "zip:<member>", "subtlexde:<member>", "xlsx:<sheet or index>:<delimiter>"); reference: the publication the file belongs to,
# and file: which file of it, so that it can be found again if the URL changes
RESOURCES = [{'name': 'SUBTLEXde_SUBTLWF.csv',
  'url': 'https://web.archive.org/web/20190502163933id_/http://crr.ugent.be/SUBTLEX-DE/SUBTLEX-DE_txt_cleaned_with_Google00.zip',
  'sha256': '0d00058488620f0bbe6b77dc7ef348e0d5ce8420c530eafb6b392d3048a66c1c',
  'file_sha256': 'f6bdc68dd3be9d9365d5e91edbea12ca9d1f8ef5e3f904019a47840df4b32ca1',
  'convert': 'subtlexde:SUBTLEX-DE_cleaned_with_Google00.txt',
  'reference': 'Marc Brysbaert, Matthias Buchmeier, Markus Conrad, Arthur M. Jacobs, Jens Bölte and Andrea Böhl, "The Word '
               'Frequency Effect: A Review of Recent Developments and Implications for the Choice of Frequency Estimates '
               'in German", Experimental Psychology 58(5), 412-424, 2011, https://doi.org/10.1027/1618-3169/a000123',
  'file': 'SUBTLEX-DE, the authors\' release: "SUBTLEX-DE_txt_cleaned_with_Google00.zip" (2011-01-09) of '
          'crr.ugent.be/SUBTLEX-DE/ (offline; Internet Archive snapshot 2019-05-02), one file '
          'SUBTLEX-DE_cleaned_with_Google00.txt (Latin-1, tab-separated: Word, WFfreqcount, spell-check OK, CUMfreqcount, '
          'SUBTLEX, lgSUBTLEX, Google00 ...; 190,500 word forms, one per lower-case form). Written as word TAB SUBTLEX '
          "(frequency per million), UTF-8, decimal point, no header. CTAP's table (github.com/ctapweb/ctap-multilingual, "
          'SUBTLEXde_SUBTLWF.csv) is a subset of 65,499 of these rows with the same values',
  'used_for': 'German WRDFRQc, WRDFRQa, WRDFRQmc, RDL2'},
 {'name': 'SUBTLEXus74286wordstextversion.txt',
  'url': 'https://www.ugent.be/pp/experimentele-psychologie/en/research/documents/subtlexus/subtlexus2.zip',
  'sha256': '67e595da1b399d2a21e25a1466a8d9f242f21a219c6bbbd3e089c4779ad83856',
  'file_sha256': 'c5f86f065fc5d057fbf366433b8c5ca550aa7c24e128362dea4394f2b29c86e4',
  'convert': 'zip:SUBTLEXus74286wordstextversion.txt',
  'reference': 'Marc Brysbaert and Boris New, "Moving beyond Kučera and Francis: A critical evaluation of current word '
               'frequency norms and the introduction of a new and improved word frequency measure for American English", '
               'Behavior Research Methods 41(4), 977-990, 2009, https://doi.org/10.3758/BRM.41.4.977',
  'file': 'SUBTLEX-US, "Zipped Text version with all 74,286 words in the corpus" (subtlexus2.zip), Ghent University',
  'used_for': 'English WRDFRQc, WRDFRQa, WRDFRQmc, RDL2'},
 {'name': 'DimLex.xml',
  'url': 'https://raw.githubusercontent.com/discourse-lab/dimlex/8dbf87e9d1c8dc5664e838a2904d0a998200a83f/DimLex.xml',
  'sha256': 'f04c6bc3b60c5b28567a6d8b4499dcf5a59a1444c4274eff9b151347547ebfdb',
  'file_sha256': 'f04c6bc3b60c5b28567a6d8b4499dcf5a59a1444c4274eff9b151347547ebfdb',
  'convert': 'copy',
  'reference': 'Manfred Stede and Carla Umbach, "DiMLex: A Lexicon of Discourse Markers for Text Generation and '
               'Understanding", COLING-ACL 1998, https://aclanthology.org/P98-2202/; Tatjana Scheffler and Manfred Stede, '
               '"Adding Semantic Relations to a Large-Coverage Connective Lexicon of German", LREC 2016, '
               'https://aclanthology.org/L16-1160/',
  'file': 'DimLex.xml of github.com/discourse-lab/dimlex, commit 8dbf87e9',
  'used_for': 'German CNC*, SMCAUSvp, SMCAUSr'},
 {'name': 'en_dimlex.xml',
  'url': 'https://raw.githubusercontent.com/discourse-lab/en_dimlex/2ecbab84f5e971d28abecc98780e7e39fb8bc931/en_dimlex.xml',
  'sha256': '5a6b8aa5823e696d980e04d993bc41dc581f8ab2a81ef4759664590b1b923d9f',
  'file_sha256': '5a6b8aa5823e696d980e04d993bc41dc581f8ab2a81ef4759664590b1b923d9f',
  'convert': 'copy',
  'reference': 'Debopam Das, Tatjana Scheffler, Peter Bourgonje and Manfred Stede, "Constructing a Lexicon of English '
               'Discourse Connectives", SIGDIAL 2018, https://aclanthology.org/W18-5042/',
  'file': 'en_dimlex.xml of github.com/discourse-lab/en_dimlex, commit 2ecbab84',
  'used_for': 'English CNC*, SMCAUSvp, SMCAUSr'},
 {'name': 'kuperman_aoa.csv',
  'url': 'https://static-content.springer.com/esm/art%3A10.3758%2Fs13428-013-0348-8/MediaObjects/13428_2013_348_MOESM1_ESM.xlsx',
  'sha256': '3f69a1332359de1cd4a7ccd3c4c3c2e39b388eeb171d6e90544709c3dc1a8a6e',
  'file_sha256': '5f63b2a916986c1bdbee20d57f72e219f1f55664829dcc8b3dec1e5df2651df3',
  'convert': 'xlsx:0:,',
  'reference': 'Victor Kuperman, Hans Stadthagen-Gonzalez and Marc Brysbaert, "Age-of-acquisition ratings for 30,000 '
               'English words", Behavior Research Methods 44(4), 978-990, 2012, https://doi.org/10.3758/s13428-012-0210-4',
  'file': 'the ratings (AoA_ratings_Kuperman_et_al_BRM.xlsx; columns Word, ..., Rating.Mean; 31,124 rows, 31,105 rated), '
          'Electronic Supplementary Material 1 (xlsx) of the erratum to the article, '
          "https://doi.org/10.3758/s13428-013-0348-8; byte-identical to the xlsx in the authors' former download "
          'crr.ugent.be/papers/AoA_ratings_Kuperman_et_al_BRM.zip (Internet Archive, 2021-05-07)',
  'used_for': 'English WRDAOAc'},
 {'name': 'brysbaert_concreteness.csv',
  'url': 'https://static-content.springer.com/esm/art%3A10.3758%2Fs13428-013-0403-5/MediaObjects/13428_2013_403_MOESM1_ESM.xlsx',
  'sha256': '1673ead761e28833a40e82c0d20f10782955ced9366d600eafeefee0f2254545',
  'file_sha256': '59b178a025369d1e1a0100eb7ac3713fa934e8a34bff2ec323cbaaf0ef546b68',
  'convert': 'xlsx:0:,',
  'reference': 'Marc Brysbaert, Amy Beth Warriner and Victor Kuperman, "Concreteness ratings for 40 thousand generally '
               'known English word lemmas", Behavior Research Methods 46(3), 904-911, 2014, '
               'https://doi.org/10.3758/s13428-013-0403-5',
  'file': 'the ratings (columns Word, Bigram, Conc.M, ...), Electronic Supplementary Material 1 (xlsx) of the article',
  'used_for': 'English WRDCNCc'},
 {'name': '13428_2016_718_MOESM1_ESM.csv',
  'url': 'https://static-content.springer.com/esm/art%3A10.3758%2Fs13428-016-0718-0/MediaObjects/13428_2016_718_MOESM1_ESM.csv',
  'sha256': '604cd68e95272514324a5831269f06d014887fbad1e7ad763272a08a6a2f8eab',
  'file_sha256': '604cd68e95272514324a5831269f06d014887fbad1e7ad763272a08a6a2f8eab',
  'convert': 'copy',
  'reference': 'Julia M. H. Birchenough, Robert Davies and Vincent Connelly, "Rated age-of-acquisition norms for over '
               '3,200 German words", Behavior Research Methods 49(2), 484-501, 2017, '
               'https://doi.org/10.3758/s13428-016-0718-0',
  'file': 'the norms (columns Word, ..., AoAestimate), Electronic Supplementary Material 1 (csv) of the article',
  'used_for': 'German WRDAOAc'},
 {'name': 'affective_norms.txt.gz',
  'url': 'https://www.ims.uni-stuttgart.de/documents/ressourcen/experiment-daten/affective_norms.txt.gz',
  'sha256': '6696b4f2f4b8eaf1f6c9330caf8d7ad9a8f3a4bc75a2360c071bee5aba42c4b9',
  'file_sha256': '6696b4f2f4b8eaf1f6c9330caf8d7ad9a8f3a4bc75a2360c071bee5aba42c4b9',
  'convert': 'copy',
  'reference': 'Maximilian Köper and Sabine Schulte im Walde, "Automatically Generated Affective Norms of Abstractness, '
               'Arousal, Imageability and Valence for 350 000 German Lemmas", LREC 2016, '
               'https://aclanthology.org/L16-1413/',
  'file': 'affective_norms.txt.gz (lemma, abstractness/concreteness, arousal, imageability, valence), IMS Stuttgart',
  'used_for': 'German WRDCNCc, WRDIMGc'},
 {'name': 'mrc_psycholinguistic_database.csv',
  'url': 'https://huggingface.co/datasets/StephanAkkerman/MRC-psycholinguistic-database/resolve/6d57ad3552ca99ec1a8c3d1b6d8090c58e4a82ec/mrc_psycholinguistic_database.csv',
  'sha256': 'd8e2e209a322c531b8e12c11cfb0aec0f01eafbff269b13eb6d32a2916baff5b',
  'file_sha256': 'd8e2e209a322c531b8e12c11cfb0aec0f01eafbff269b13eb6d32a2916baff5b',
  'convert': 'copy',
  'reference': 'Max Coltheart, "The MRC Psycholinguistic Database", Quarterly Journal of Experimental Psychology 33A, '
               '497-505, 1981; Michael Wilson, "MRC Psycholinguistic Database: Machine-usable dictionary, version 2.00", '
               'Behavior Research Methods, Instruments & Computers 20(1), 6-10, 1988',
  'file': 'mrc_psycholinguistic_database.csv of huggingface.co/datasets/StephanAkkerman/MRC-psycholinguistic-database, '
          'commit 6d57ad35 (the file duui-coh-metrix 0.7.0 downloads at build)',
  'used_for': 'English WRDFAMc, WRDIMGc, WRDMEAc, WRDAOAc@MRC, WRDCNCc@MRC'},
 {'name': 'stan2uni.ini',
  'url': 'https://raw.githubusercontent.com/amir-zeldes/depedit/96ad44c82857dee74bf30d6a1d99494e13d173e5/examples/stan2uni.ini',
  'sha256': '30d5da07f7ba8da7139169591ed867ba5e619e4d78dd464a9f357302f3208e14',
  'file_sha256': '30d5da07f7ba8da7139169591ed867ba5e619e4d78dd464a9f357302f3208e14',
  'convert': 'copy',
  'reference': 'Siyao Peng and Amir Zeldes, "All Roads Lead to UD: Converting Stanford and Penn Parses to English Universal '
               'Dependencies with Multilayer Annotations", LAW-MWE-CxG 2018, https://aclanthology.org/W18-4918/',
  'file': 'examples/stan2uni.ini of github.com/amir-zeldes/depedit, commit 96ad44c8 (Stanford Dependencies -> UD rules)',
  'used_for': 'English input with ClearNLP labels (spaCy): mapping to UD'}]


def download(url: str) -> bytes:
    request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(request, timeout=300) as response:
        return response.read()


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def cell(value) -> str:
    """a spreadsheet value as text: empty for no value, floats with 15 significant digits (as spreadsheets export them)"""
    if value is None:
        return ""
    if isinstance(value, float):
        return format(value, ".15g")
    return str(value)


def xlsx_to_csv(data: bytes, sheet: str, delimiter: str) -> bytes:
    """one sheet (name, or index) as delimited text, UTF-8, LF; the stored values of formula cells; completely empty rows
    are left out (the Kuperman sheet has 194)"""
    import openpyxl
    workbook = openpyxl.load_workbook(io.BytesIO(data), read_only=True, data_only=True)
    worksheet = workbook.worksheets[int(sheet)] if sheet.isdigit() else workbook[sheet]
    out = io.StringIO()
    writer = csv.writer(out, delimiter=delimiter, lineterminator="\n")
    for row in worksheet.iter_rows(values_only=True):
        if all(v is None for v in row):
            continue
        writer.writerow(cell(v) for v in row)
    return out.getvalue().encode("utf-8")


def convert(data: bytes, how: str) -> bytes:
    if how == "copy":
        return data
    kind, _, rest = how.partition(":")
    if kind == "zip":
        with zipfile.ZipFile(io.BytesIO(data)) as archive:
            return archive.read(rest)
    if kind == "subtlexde":
        # the authors' list (Latin-1, decimal comma, header) as the core reads it: word TAB frequency per million (column
        # SUBTLEX), UTF-8, decimal point, no header; the values are copied as text
        with zipfile.ZipFile(io.BytesIO(data)) as archive:
            text = archive.read(rest).decode("latin-1")
        rows = csv.DictReader(io.StringIO(text, newline=""), delimiter="\t")
        return "".join(f"{r['Word']}\t{r['SUBTLEX'].replace(',', '.')}\n" for r in rows).encode("utf-8")
    if kind == "xlsx":
        sheet, _, delimiter = rest.partition(":")
        return xlsx_to_csv(data, sheet, delimiter)
    raise ValueError(how)


def fetch(resource: dict, directory: Path, force: bool) -> dict:
    target = directory / resource["name"]
    if target.exists() and not force:
        found = sha256(target.read_bytes())
        if found != resource["file_sha256"]:
            raise SystemExit(f"{target} exists but is not the expected file (SHA-256 {found}, expected {resource['file_sha256']}); "
                             f"remove it or download again with --force")
        print(f"exists, checked: {target}")
        return {**resource, "downloaded": None}
    print(f"downloading {resource['name']} from {resource['url']}")
    try:
        data = download(resource["url"])
    except OSError as e:
        raise SystemExit(f"{resource['url']}: {e}. Needed: {resource['file']}; {resource['reference']}")
    if sha256(data) != resource["sha256"]:
        raise SystemExit(f"{resource['url']}: SHA-256 {sha256(data)}, expected {resource['sha256']}; the source has changed, "
                         f"check it before using it (nothing written). Needed: {resource['file']}; {resource['reference']}")
    content = convert(data, resource["convert"])
    if sha256(content) != resource["file_sha256"]:
        raise SystemExit(f"{resource['name']}: the converted file has SHA-256 {sha256(content)}, expected {resource['file_sha256']} "
                         f"(nothing written); the conversion depends on the pinned versions of the dependencies (openpyxl)")
    target.write_bytes(content)
    return {**resource, "downloaded": datetime.date.today().isoformat()}


def download_all(folder, force: bool = False, nltk_data: bool = True) -> Path:
    """download every resource (not GermaNet) into folder; returns the folder"""
    folder = Path(folder).expanduser()
    folder.mkdir(parents=True, exist_ok=True)
    records = [fetch(r, folder, force) for r in RESOURCES]
    (folder / "sources.json").write_text(json.dumps(records, indent=1, ensure_ascii=False) + "\n")
    if nltk_data:
        import nltk
        for package in NLTK_PACKAGES:
            if not nltk.download(package, download_dir=str(folder / "nltk_data"), quiet=True, raise_on_error=True):
                raise SystemExit(f"NLTK data {package} could not be downloaded")
    print(f"Done: {folder}. Use Settings(data_dir=\"{folder}\") or TTLAB_COH_METRIX_DATA_DIR={folder}. "
          "GermaNet is not downloaded: Settings(germanet_path=...).")
    return folder
