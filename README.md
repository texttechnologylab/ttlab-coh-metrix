# ttlab-coh-metrix

Coh-Metrix 3.0 for German and English, as a Python library. It computes 117
indices (the 106 of Coh-Metrix 3.0 and 11 project-only readability formulas)
from a document that is already segmented, tagged and parsed; with the variants
of other methods (the textstat library, the CLEAR Text Easability models), a
German document gets up to 145 records, an English one up to 138. The indices
include descriptive, referential-cohesion, LSA, lexical-diversity, connective,
situation-model, syntactic-complexity, word-information, and readability
measures. Every index carries its Coh-Metrix 3.0 label and an internal label
that names the resources used where they differ from or replace those of
Coh-Metrix 3.0 (see [Index labels](#index-labels)).

The implementation and its validation are described in the paper
[Coh-Metrix for German](https://arxiv.org/abs/2612.02824) (see [Cite](#cite)).
More about the Coh-Metrix implementation by the TTLab:
[cohmetrix.core.texttechnologylab.org](https://cohmetrix.core.texttechnologylab.org/).

## Install

```
pip install ttlab-coh-metrix
```

Python 3.14 or later.

## Quick start

Download the resources that may not be shipped with the package (once, into a
folder of your choice; see [Resources](#resources)) and an example document,
an English text of three paragraphs, already segmented, tagged, parsed, and
with token vectors:

```
ttlab-coh-metrix download ~/coh-metrix-data
curl -O https://raw.githubusercontent.com/texttechnologylab/ttlab-coh-metrix/main/examples/document_en.json
```

```python
import json

from ttlab_coh_metrix import CohMetrix, Settings

with open("document_en.json", encoding="utf-8") as f:
    document = json.load(f)                  # the input JSON as a dict

cm = CohMetrix(Settings(data_dir="~/coh-metrix-data"))
records = cm.analyze(document)
for r in records:
    print(r.label_ttlab, r.value, r.error)
```

All 138 English records get a value. Your own documents need the same
preprocessing (see [Input](#input) and
[Prerequisites and preprocessing](#prerequisites-and-preprocessing)); the
example was segmented with SoMaJo, tagged and parsed with Stanza, and has the
vectors of spaCy's `en_core_web_lg`. German needs GermaNet in addition
(`Settings(germanet_path=...)`, see [GermaNet](#germanet)). Without the
resources the library runs too, and the records that need a missing resource
use a fallback or have no value.

## Python API

- `CohMetrix(settings=None, **kwargs)`: loads the resources. Pass a `Settings`
  object or its fields as keyword arguments; without either, the settings come
  from the environment (see [Configuration](#configuration)).
- `CohMetrix.analyze(document, *, include=None, exclude=None, all_records=None)`:
  the records of one document, in output order. `document` is a dict in the
  [input format](#input) (or `ttlab_coh_metrix.records.TextImagerRequest`).
  `include` and `exclude` take index names as a list or a comma-separated
  string (see [Selecting indices](#selecting-indices)); given here, they
  replace the document's `include_indices` / `exclude_indices`. `all_records`
  also outputs the fallbacks next to their main record (see
  [Fallbacks](#fallbacks)).
- `CohMetrix.catalog()`: every record (indices, fallbacks, variants) with its
  group, public label, internal label per language (vectors as `*`), kind
  (`main`, `fallback`, `variant`), comparability and version per language.
- `CohMetrix.versions(language)`: what the values depend on beyond the input:
  hashes of the code, the LSA settings, the Text Easability model and which
  resources were found (`errors` names what could not be determined, e.g. the
  WordNet version without the NLTK data).
- `CohMetrix.supported_languages`: `["de", "en"]`.

Each record has the fields `index`, `type_name`, `label_v3`, `label_ttlab`,
`label_v2`, `description`, `value`, `error` and `version` (see
[Index labels](#index-labels) and [Result semantics](#result-semantics)).

Errors: `UnsupportedInput` (a language other than German or English, or
Universal Dependencies version 1 input) and `InvalidParameter` (e.g.
`all_records` is neither `true` nor `false`), both subclasses of `ValueError`.

**One configuration per process.** The resources are loaded once per process,
when the first `CohMetrix` is created. Further `CohMetrix` objects with the
same settings share them; one with other settings raises `RuntimeError`. Use a
new process for other settings. `import ttlab_coh_metrix` loads nothing.

## Input

A document is a JSON object (a Python dict) with its paragraphs, their
sentences and their tokens. Offsets are character offsets into `text`.

```json
{
  "language": "de",
  "text": "Der Hund schläft.",
  "paragraphs": [{
    "begin": 0, "end": 17, "text": "Der Hund schläft.",
    "sentences": [{
      "begin": 0, "end": 17, "text": "Der Hund schläft.",
      "tokens": [
        {"begin": 0, "end": 3, "text": "Der", "lemma": "der", "pos_value": "ART", "pos_coarse": "DET",
         "dep_type": "det", "head_index": 1, "morph_number": "Sing"},
        {"begin": 4, "end": 8, "text": "Hund", "lemma": "Hund", "pos_value": "NN", "pos_coarse": "NOUN",
         "dep_type": "nsubj", "head_index": 2, "morph_number": "Sing"},
        {"begin": 9, "end": 16, "text": "schläft", "lemma": "schlafen", "pos_value": "VVFIN", "pos_coarse": "VERB",
         "dep_type": "root", "head_index": 2, "morph_person": "3", "morph_number": "Sing",
         "morph_tense": "Pres", "morph_verbform": "Fin", "morph_mood": "Ind"},
        {"begin": 16, "end": 17, "text": ".", "lemma": ".", "pos_value": "$.", "pos_coarse": "PUNCT",
         "dep_type": "punct", "head_index": 2}
      ]
    }]
  }]
}
```

This minimal document shows the format only: it has no token vectors, so the
LSA indices, `SMCAUSlsa` and the Text Easability components have no value (see
[Vectors](#vectors)); a single sentence leaves more indices without a value.
The example of the [Quick start](#quick-start) is a complete document.

Document fields:

| Field | Meaning |
|---|---|
| `language` | `de` or `en` (also e.g. `de-DE`, `deu`, `English`); other languages are refused |
| `text` | the document text |
| `paragraphs` | the paragraphs, each with `begin`, `end`, `text` and `sentences` |
| `include_indices`, `exclude_indices` | optional, comma-separated index names (see [Selecting indices](#selecting-indices)) |
| `all_records` | optional, `"true"` or `"false"` (default) (see [Fallbacks](#fallbacks)) |
| `vectors_source`, `vectors`, `vectors_available`, `vectors_model` | optional, the token vectors (see [Vectors](#vectors)) |

Sentences have `begin`, `end`, `text` and `tokens`. Token fields:

| Field | Meaning |
|---|---|
| `begin`, `end`, `text` | the span and the word; for the two words of a split contraction (German "im" = "in" + "dem") both have the span of the token and `text` is the word |
| `lemma` | the lemma |
| `pos_value` | the language-specific tag (STTS, Penn Treebank) |
| `pos_coarse` | the UPOS tag |
| `dep_type` | the Universal Dependencies v2 relation; the root `root` (or `--`) |
| `head_index` | the index of the head among the tokens of the sentence (zero-based); the root has its own index |
| `morph_person`, `morph_number`, `morph_tense`, `morph_verbform`, `morph_mood`, `morph_number_psor` | the UD features `Person`, `Number`, `Tense`, `VerbForm`, `Mood`, `Number[psor]` |
| `is_alpha`, `is_punct` | optional; derived from `text` if missing |
| `vector`, `has_vector` | optional, the token vector (see [Vectors](#vectors)) |

Noun chunks are built from the UD tree. If no usable vector or comparison can
be constructed, the affected result is `None`.

## Prerequisites and preprocessing

The syntactic rules read Universal Dependencies version 2, with lemma, POS
(language-specific tag and UPOS), morphological features (including
`Number[psor]`, `VerbForm`, `Mood`) and token vectors for the `LSA*` indices
and `SMCAUSlsa`.

The values are verified with this preprocessing (the reference preprocessing of
Coh-Metrix 0.4.0-py):

1. paragraphs: chonky (German) or wtpsplit (English);
2. sentences: wtpsplit within each paragraph;
3. tokens: SoMaJo within each sentence (`de_CMC` / `en_PTB`);
4. Stanza (`de|en/default_accurate`): POS, lemma, morphology, UD dependencies;
   German contractions split into two words ("zum" -> "zu" + "dem");
5. spaCy (`*_lg` models): one token vector per Stanza word (`SPACYlg`).

Other UD parsers can be used; the values then depend on their annotations.

## Best effort without UD

Input with spaCy's labels is mapped to UD, as far as that is possible without a
UD parser; the input is not changed. The scheme is detected from the labels:

| Input | Mapping | Group |
|---|---|---|
| UD v2 | none | none |
| German TIGER (spaCy `de_core_news_*`) | renaming table by label and part of speech; the TIGER tree is kept (the finite auxiliary, the preposition and the copula stay heads) | `TIGERmap` |
| English ClearNLP (spaCy `en_core_web_*`) | [DepEdit](https://github.com/amir-zeldes/depedit) with its Stanford Dependencies to UD rules (`stan2uni.ini`; Siyao Peng and Amir Zeldes, ["All Roads Lead to UD: Converting Stanford and Penn Parses to English Universal Dependencies with Multilayer Annotations"](https://aclanthology.org/W18-4918/), LAW-MWE-CxG 2018), after our rules for the ClearNLP labels Stanford Dependencies does not have (`clearnlp_additions.ini`: the copula as head of `attr` / `acomp`, `relcl`, `dative`, `agent`, `oprd`); relabels and restructures the tree | `CLEARNLPmap` |
| UD v1, other schemes | refused (`UnsupportedInput`) | |

The records that read the dependency relations get the group after the public
label, e.g. `SYNNP_TIGERmap`, `SMCAUSr_CLEARNLPmap_WN_DIMLEXeng_GUM`: the
connectives (`CNC*` with DiMLex), `DRAP`, `DRGERUND`, `DRINF`, `DRNEG`, `DRNP`,
`DRPP`, `DRPVAL`, `DRVP`, `SMCAUSv`, `SMCAUSvp`, `SMCAUSr`, `SMINTEp`,
`SMINTEr`, `SMTEMP`, `SYNLE`, `SYNNP`, `SYNSTRUTa`, `SYNSTRUTt` and `RDL2`. The
Text Easability components (`PC*`) are `None` with an error: their models are
fitted on UD input.

**Known limits.** English (restructured) comes close to UD input; e.g. SYNNP
0.61/0.94/0.72 on three short test texts with spaCy against 0.62/0.86/0.62
with Stanza. German keeps the TIGER tree, so the indices that need UD structure
are clearly off: SYNNP 0.39/0.75/0.56 against 0.90/1.00/0.67 with Stanza (the
preposition stays the head of its noun), DRPVAL is always 0 (the auxiliary
stays the head, so there is no `aux:pass`), RDL2 differs too. The segmentation
also differed in these comparisons, so the numbers are no clean measurement of
the mapping alone. Use a UD parser (Stanza) for German.

## Configuration

`Settings` holds the paths of the resources and the LSA options. Every field
can be given as an argument or as the environment variable
`TTLAB_COH_METRIX_<FIELD>` (e.g. `TTLAB_COH_METRIX_GERMANET_PATH`). Order: the
argument, the environment variable, the file in `data_dir`, the default. A
resource whose path is not set or does not exist is not available. An unknown
field (e.g. `germanet=` instead of `germanet_path=`) is an error.

| Field | Meaning | Default |
|---|---|---|
| `data_dir` | the folder of `ttlab-coh-metrix download`; the default of the paths below | none |
| `germanet_path` | the GermaNet XML folder (e.g. `GN_V180_XML`) | none |
| `dimlex_path`, `dimlex_en_path` | DiMLex, DiMLex-Eng | in `data_dir` |
| `subtlex_de_path`, `subtlex_us_path` | SUBTLEX-DE, SUBTLEX-US | in `data_dir` |
| `koeper_path`, `birchenough_path` | German norms (Köper & Schulte im Walde, Birchenough et al.) | in `data_dir` |
| `brysbaert_path`, `kuperman_path` | English norms (Brysbaert et al., Kuperman et al.) | in `data_dir` |
| `mrc_en_path` | the MRC Psycholinguistic Database (English) | in `data_dir` |
| `nltk_data_path` | NLTK data with `wordnet`, `omw-1.4`, `cmudict` | `data_dir/nltk_data`, else NLTK's own search path |
| `depedit_stan2uni_path` | DepEdit's `stan2uni.ini` (English input with ClearNLP labels) | in `data_dir` |
| `dimlex_en_weights_path` | GUM weights of the English connectives | shipped |
| `easability_model_path`, `easability_model_path_en` | the Text Easability models (German, English) | shipped |
| `lsa_use_truncated_svd`, `lsa_svd_components` | LSA with TruncatedSVD, and its number of components | `false`, `100` |

## Resources

| Kind | Resources | What you do |
|---|---|---|
| Shipped with the package | Wikipedia frequency samples, German MRC translation, GUM weights, Text Easability models, our DepEdit rules for ClearNLP | nothing |
| Downloadable | English MRC database, NLTK data (WordNet, Open Multilingual Wordnet, CMU Pronouncing Dictionary), DepEdit's `stan2uni.ini`, SUBTLEX-US, SUBTLEX-DE, DiMLex, DiMLex-Eng, Kuperman, Brysbaert, Birchenough, Köper & Schulte im Walde | `ttlab-coh-metrix download <folder>`, then `Settings(data_dir=<folder>)` |
| Supplied by the user | GermaNet | obtain it yourself, then `Settings(germanet_path=...)` |

```
ttlab-coh-metrix download ~/coh-metrix-data
```

The downloader writes every file with the name `data_dir` expects. It checks
each source and each file written against the SHA-256 it had when the
downloader was written; a file already in the folder is checked too and kept
only if it matches (a different file is an error, `--force` downloads it
again). It writes `sources.json` (source, publication, checksums). The NLTK
data is fetched with NLTK's own downloader into the subfolder `nltk_data`,
without checksums. `--no-nltk` skips it. The resources come with their own
terms of use; using them is your responsibility. GermaNet is never downloaded.

### Fallbacks

Without a resource the library runs. A record with a **fallback** then uses it
instead of the missing resource, under its own internal label (label rule 7):
the connectives and causal particles use LLM-generated lists (`CNCAll_LLMlist`
instead of `CNCAll_DIMLEX`), the frequencies the Wikipedia samples
(`WRDFRQc_WIKI` instead of `WRDFRQc_SUBTLEX`), the norms the MRC database
(`WRDAOAc_MRC` instead of `WRDAOAc_KUPERMAN`), and the German causal and
intentional verbs seed lists (see [GermaNet](#germanet)). A fallback is computed
only then, unless all records are requested (`all_records`). The other records
that need a missing resource are `None` with the error
`resource not available: ...`; the Text Easability components that need it as
input are `None` (the models take only inputs from the resources they were
fitted on).

With `all_records` the selected indices also get their fallbacks next to the
main record when its resources are available, e.g. to show every value side by
side. The selection applies as before (`include="WRDFRQc"` with
`all_records=True` gives `WRDFRQc_SUBTLEX` and `WRDFRQc_WIKI`). A missing
resource still makes the fallback replace its main record, and only then does
the fallback's description name the missing resource.

### Shipped and downloadable resources

| Resource | Used for |
|---|---|
| MRC Psycholinguistic Database (`mrc_psycholinguistic_database.csv`, downloaded) | English WRDFAMc, WRDIMGc, WRDMEAc; fallback `_MRC` of WRDAOAc, WRDCNCc |
| MRC translated into German (`mrc_psycholinguistic_database_de.csv`, shipped) | German WRDFAMc, WRDMEAc; fallback `_MRCtr` of WRDAOAc, WRDCNCc, WRDIMGc |
| Wikipedia frequency samples (`word_frequencies_{de,en}_*wiki-20220301-sample10000.csv`, shipped) | fallback `_WIKI` of WRDFRQ*, RDL2 (without SUBTLEX) |
| GUM weights (`gum_weights_en.csv`, shipped): how often 22 ambiguous English adverbs are connectives, counted on the GUM annotations (Amir Zeldes, ["The GUM corpus: creating multilayer resources in the classroom"](https://doi.org/10.1007/s10579-016-9343-x), Language Resources and Evaluation 51(3), 581-612, 2017); counts, no text | English connectives (`DIMLEXeng_GUM`) |
| Text Easability models (`easability/*.json`, shipped) | PC* |
| Princeton WordNet 3.0, Open Multilingual Wordnet 1.4, CMU Pronouncing Dictionary (NLTK data, downloaded) | English WRDPOLc, WRDHYP*, SMCAUSv, SMINTEp, SMCAUSwn, SMCAUSvp, SMCAUSr; English syllables |
| DepEdit rules: `clearnlp_additions.ini` (ours, shipped) and DepEdit's `stan2uni.ini` (`examples/stan2uni.ini` of [github.com/amir-zeldes/depedit](https://github.com/amir-zeldes/depedit), commit 96ad44c8, downloaded) | best effort, English: without `stan2uni.ini`, English input with ClearNLP labels gets an error for every index |
| `SUBTLEXde_SUBTLWF.csv`: SUBTLEX-DE word frequencies per million; tab-separated, word and frequency per line, no header. Marc Brysbaert, Matthias Buchmeier, Markus Conrad, Arthur M. Jacobs, Jens Bölte and Andrea Böhl, ["The Word Frequency Effect: A Review of Recent Developments and Implications for the Choice of Frequency Estimates in German"](https://doi.org/10.1027/1618-3169/a000123), Experimental Psychology 58(5), 412-424, 2011. The authors' release `SUBTLEX-DE_txt_cleaned_with_Google00.zip` (crr.ugent.be/SUBTLEX-DE/, offline; [Internet Archive snapshot](https://web.archive.org/web/2019/http://crr.ugent.be/subtlex-de/)): all 190,500 word forms, column `SUBTLEX`. Not CTAP's table (`SUBTLEXde_SUBTLWF.csv` of [ctapweb/ctap-multilingual](https://github.com/ctapweb/ctap-multilingual)), a subset of 65,499 of these forms by an undocumented rule: with it, rare words are not found and drop out of the means, so the German frequency indices and RDL2 come out higher | German WRDFRQc, WRDFRQa, WRDFRQmc, RDL2 |
| `SUBTLEXus74286wordstextversion.txt`: SUBTLEX-US, column `SUBTLWF` of the text version. Marc Brysbaert and Boris New, ["Moving beyond Kučera and Francis: A critical evaluation of current word frequency norms and the introduction of a new and improved word frequency measure for American English"](https://doi.org/10.3758/BRM.41.4.977), Behavior Research Methods 41(4), 977-990, 2009 | English WRDFRQc, WRDFRQa, WRDFRQmc, RDL2 |
| `DimLex.xml`: DiMLex, lexicon of German discourse connectives. Manfred Stede and Carla Umbach, ["DiMLex: A Lexicon of Discourse Markers for Text Generation and Understanding"](https://aclanthology.org/P98-2202/), COLING-ACL 1998; Tatjana Scheffler and Manfred Stede, ["Adding Semantic Relations to a Large-Coverage Connective Lexicon of German"](https://aclanthology.org/L16-1160/), LREC 2016; [github.com/discourse-lab/dimlex](https://github.com/discourse-lab/dimlex) | German CNC*, SMCAUSvp, SMCAUSr |
| `en_dimlex.xml`: DiMLex-Eng. Debopam Das, Tatjana Scheffler, Peter Bourgonje and Manfred Stede, ["Constructing a Lexicon of English Discourse Connectives"](https://aclanthology.org/W18-5042/), SIGDIAL 2018; [github.com/discourse-lab/en_dimlex](https://github.com/discourse-lab/en_dimlex) | English CNC*, SMCAUSvp, SMCAUSr |
| `kuperman_aoa.csv`: age-of-acquisition ratings, columns `Word`, `Rating.Mean` (years). Victor Kuperman, Hans Stadthagen-Gonzalez and Marc Brysbaert, ["Age-of-acquisition ratings for 30,000 English words"](https://doi.org/10.3758/s13428-012-0210-4), Behavior Research Methods 44(4), 978-990, 2012 | English WRDAOAc |
| `brysbaert_concreteness.csv`: concreteness ratings, columns `Word`, `Conc.M` (1-5; rows with `Bigram` other than 0 are skipped). Marc Brysbaert, Amy Beth Warriner and Victor Kuperman, ["Concreteness ratings for 40 thousand generally known English word lemmas"](https://doi.org/10.3758/s13428-013-0403-5), Behavior Research Methods 46(3), 904-911, 2014 | English WRDCNCc |
| `13428_2016_718_MOESM1_ESM.csv`: rated age-of-acquisition norms, columns `Word`, `AoAestimate` (years; Latin-1). Julia M. H. Birchenough, Robert Davies and Vincent Connelly, ["Rated age-of-acquisition norms for over 3,200 German words"](https://doi.org/10.3758/s13428-016-0718-0), Behavior Research Methods 49(2), 484-501, 2017 | German WRDAOAc |
| `affective_norms.txt.gz`: automatically extended norms, columns abstractness/concreteness and imageability (0-10). Maximilian Köper and Sabine Schulte im Walde, ["Automatically Generated Affective Norms of Abstractness, Arousal, Imageability and Valence for 350 000 German Lemmas"](https://aclanthology.org/L16-1413/), LREC 2016 | German WRDCNCc, WRDIMGc |

### GermaNet

German lexical-semantic indices use GermaNet through `germanetpy`. GermaNet is
not included and never downloaded: obtain it from the University of Tübingen
([GermaNet](https://uni-tuebingen.de/en/142806)) and set `germanet_path` to its
XML folder (e.g. `GN_V180_XML`).

Without GermaNet:

- German causal and intentional verbs come from hand-written seed lists (11
  causal, 12 intentional verbs), named in the label: `SMCAUSv_SEEDlist`
  instead of `SMCAUSv_GN`.
- GermaNet-dependent polysemy, hypernymy, and semantic verb-overlap results are
  `None`.
- German `SMTEMP` is computed from the UD annotations (tense and mood features,
  auxiliaries and participles). GermaNet is only needed for `am`/`beim`
  progressive constructions whose noun is not tagged as a verb, to decide
  whether the noun is a nominalized verb. Without GermaNet, the sentence pairs
  that contain such a sentence are excluded, the label drops `GN`
  (`SMTEMP_LLMlist`), and the index is `None` only if no valid pair remains.

English lexical-semantic indices use WordNet instead and do not need GermaNet.

### MRC psycholinguistic ratings

The English resource `mrc_psycholinguistic_database.csv` comes from the public
[MRC Psycholinguistic Database dataset](https://huggingface.co/datasets/StephanAkkerman/MRC-psycholinguistic-database).
The implementation reads the ratings for age of acquisition, familiarity,
concreteness, imageability, and Colorado meaningfulness. The public source
contains approximately 150,000 lexical records; 9,335 of them (4,890 distinct
words) have at least one available target rating and therefore provide usable
coverage for these indices. Where the source has several records of a word, the first
non-missing rating is used.

`mrc_psycholinguistic_database_de.csv` is a project-specific German derivative.
The English headwords were translated with DeepL, normalized to German lemmas,
and duplicate translations were merged by averaging the available ratings.
The current resource contains 4,275 non-empty unique German entries. It is
therefore an approximation and not an independent German norming study. In
both MRC files, a rating of `0` is treated as the database's missing-value
marker and is not included in averages.

The norms are looked up by lemma (exact case first, then lower case; German
also with old spellings and "ss" for "ß"). Age of acquisition and concreteness
(both languages) and German imageability come from the native norms above; MRC
is their fallback (`_MRC` / `_MRCtr`), computed only if these norms are not
available. The norms are on different scales (MRC 100-700, Kuperman and
Birchenough years, Brysbaert 1-5, Köper 0-10), so values of different resources
are not comparable.

### Word frequencies

WRDFRQc, WRDFRQa and WRDFRQmc are the mean (WRDFRQmc: the mean per sentence of
the minimum) of the **base-10 logarithm** of the frequency per million. Main
record: SUBTLEX (SUBTLEX-US, SUBTLEX-DE, see above). Words not in the list are
left out rather than counted with frequency 0.

The fallback `_WIKI`, computed only if SUBTLEX is not available, uses the files
`word_frequencies_en_enwiki-20220301-sample10000.csv` and
`word_frequencies_de_dewiki-20220301-sample10000.csv`: project resources
derived from 10,000-article samples of the English and German Wikipedia dumps
dated 2022-03-01, normalized to frequencies per million, with the same
logarithm.

Both replace the non-public CELEX data of the original Coh-Metrix, so the
absolute values are not comparable with CELEX-based Coh-Metrix output. The
logarithm deviates from the book, which describes WRDFRQc as the raw mean (see
[Index definitions and deviations](#index-definitions-and-deviations)).

### Syllable counts

- German: the vowel nuclei of the spelling, with ä, ö, ü and y as vowels,
  diphthongs and double vowels as one nucleus, hyphenated words counted by
  their parts, and short words with several capitals read letter by letter
  ("USA" 3, "AfD" 3). This rule comes from Coh-Metrix 0.4.0-py (Maxim Konca)
  and replaced Pyphen, which never splits off a single vowel ("Abend" 1).
  Against syllable nuclei counted from the German Wiktionary's IPA it is exact
  for 98.1 % of the tokens of his reference texts (Pyphen 93.6 %); this is his
  measurement, not verified by us.
- English: the CMU Pronouncing Dictionary, else a spelling rule; a clitic
  ("n't", "'s") counts what it adds to its host.
- The second word of a split German contraction counts 0 syllables and 0
  letters ("im" = "in" + "dem" counts as "im").

### Readability formulas and textstat

The main records of the readability formulas (`RDFRE`, `RDFKGL` and the
project-only `RD*_ext`) are computed from the library's own units: the
sentences of DESSC, the words of DESWC, the syllables of DESWLsy, the letters of
DESWLlt. So RDFRE and RDFKGL follow from DESSL and DESWLsy as Coh-Metrix 3.0
defines them. Constants, thresholds and easy-word lists are those of textstat
0.7.12; German RDFRE uses Amstad's constants (180, 1, 58.5). Fog, Dale-Chall and
Spache count "difficult words" with textstat's per-language easy-word list, so
their labels carry `TEXTSTATlist` (`RDFOG_ext_TEXTSTATlist`).

Three counts follow the authors of the formulas:

- `RDARI_ext` counts every character except white space as a stroke,
  punctuation marks included, as E. A. Smith and R. J. Senter define it
  ([*Automated Readability Index*](https://archive.org/details/DTIC_AD0667273),
  AMRL-TR-66-220, Aerospace Medical Research Laboratories, 1967, p. 7) and as
  textstat counts.
- `RDLW_ext` counts the words as written, as textstat does. A further word of a
  split contraction or an English clitic ("dem" in "zum", "n't" in "don't") adds
  its syllables to the word before it. It gets no point and no place of its own
  in the 100-word sample.
- English `RDDCRS_ext` counts a regular plural, past tense or -ing form of a
  listed word ("houses", "walked", "running") as familiar, as Edgar Dale and
  Jeanne S. Chall do ("A Formula for Predicting Readability", Educational
  Research Bulletin 27, 11-20, 1948). textstat looks a word up as written. Fog
  and Spache keep the plain lookup, and German is unchanged.

None of the three is an input of a Text Easability model.

The variant `_TEXTSTAT` (e.g. `RDFRE_TEXTSTAT`) is computed by the textstat
library itself, in the version of the package `textstat-ttlab` (textstat 0.7.12
with a German easy-word list). textstat gets the raw text and does its own
sentence and word splitting, so its counts can differ from the main records:

| Index | Language-specific part in textstat |
|---|---|
| RDFRE | German uses Amstad's constants (180, 1, 58.5) instead of Flesch's |
| RDFOG_ext, RDDCRS_ext, RDSPACHE_ext | "Difficult words" from a per-language easy-word list; the German list (2,579 words) is a translation and manual adaptation of the English Dale-Chall/Spache list |
| RDFKGL, RDSMOG_ext, RDLW_ext, RDWSTF1-4_ext | Only syllable counting: Pyphen for German, the CMU Pronouncing Dictionary with Pyphen as fallback for English |
| RDARI_ext, RDCLI_ext | None (characters, words, sentences) |

### Text Easability models

The Text Easability components (`PC*`, indices 12-27) are z scores and
percentiles of a principal component analysis. The original components
(Arthur C. Graesser, Danielle S. McNamara and Jonna M. Kulikowich,
["Coh-Metrix: Providing Multilevel Analyses of Text Characteristics"](https://doi.org/10.3102/0013189X11413260),
Educational Researcher 40(5), 223-234, 2011) come from the non-public TASA
corpus, so the models here are fitted again on other reference corpora:

| Records | Model | Reference corpus |
|---|---|---|
| `PC*_REFIT_REFa` (English), `PC*_REFIT_REFv1` (German), main records | `text_easability_en_refa-en-rr-gn-cr5.json`, `text_easability_de_refv1-ud-rr-cr5.json` (Maxim Konca) | 9 registers × 1,000 passages of 250-350 words each (news report, personal narrative, encyclopedia, informational description, research and expert, how-to, opinion/review/advice, persuasion/commercial, fiction). English: FineWeb sample-10BT, wiki40b, Wikinews, Intereconomics, fiction 1900-1918 from PG-19; German: FineWeb-2 and other web sources, fiction 1900-1930 from de-Corp. PCA on standardized inputs with Varimax rotation; the English components are named by their congruence with the German model |
| `PC*_REFIT_CLEAR` (English), `PC*_REFIT_CLEARtr` (German), variants | `text_easability_en_clear.json`, `text_easability_de_cleartr.json` | the [CommonLit Ease of Readability (CLEAR) corpus](https://github.com/scrosseye/CLEAR-Corpus) (Crossley et al., 2022), 4,724 excerpts; German: CLEAR translated into German (Kolibri-1 Q4_K_M, 4,669 excerpts without truncated translations and paragraph mismatches). Fitted on the values of version 0.8.2 |

On the same CLEAR texts the two model families agree for most components (z
score correlation 0.80-0.98), except German Temporality and, in English, Verb
cohesion and Temporality: there the English main model names the components the
other way round (its "Semantic overlap", PCVERB, is the CLEAR model's PCTEMP;
its "Third-person narration", PCTEMP, is the CLEAR model's PCVERB with the
opposite sign). In both CLEAR models, Temporality does not fit its markers
(marker score 0.08 English, 0.11 German).

The CLEAR models were first fitted on values that counted SMINTEr's
intentional particles as fixed phrases. Since 0.8.0 this library counts them as
purpose clauses on the parse (see
[Index definitions and deviations](#index-definitions-and-deviations)), so the
`PC*_REFIT_CLEAR` / `PC*_REFIT_CLEARtr` records were `None` in 0.8.0-0.8.2.
Version 0.8.3 ships the models refitted on the values of 0.8.2 (same texts,
preprocessing and procedure). SMINTEr is one of the 49 inputs of the CLEAR
models, not of the main models. The German model is practically unchanged (z
score correlation with the earlier model 0.99 or higher per component); in
English, where the earlier word list found few intentional particles, the
components keep their markers but shift (correlation 0.87-0.995), most for Verb
cohesion (0.87), which now also loads on SMINTEr.

How the components are computed: the inputs are standardized with the reference
corpus' mean and SD, the z score is the weighted sum, the percentile the share
of reference texts with a lower z. An input that is also undefined in some
reference texts (e.g. causal cohesion without causal verbs) counts as the
reference mean; if any other input is undefined (empty document, single
sentence), the components are `None`. The models only take inputs computed with
the resources they were fitted on (including the token vectors `SPACYlg`). The
component descriptions use the names of Coh-Metrix 3.0; where a refitted
component carries other markers, the model's own name is added, e.g. "Text
Easability PC Verb cohesion (in this model: Semantic overlap), z score"
(provisional).

The models of earlier versions are shipped too (`easability/`); set
`easability_model_path` / `easability_model_path_en` to use them.

## Index definitions and deviations

The indices follow Coh-Metrix 3.0 as published: Danielle S. McNamara, Arthur C.
Graesser, Philip M. McCarthy and Zhiqiang Cai,
[*Automated Evaluation of Text and Discourse with Coh-Metrix*](https://doi.org/10.1017/CBO9780511894664),
Cambridge University Press, 2014 ("the book"); Arthur C. Graesser, Danielle S.
McNamara, Max M. Louwerse and Zhiqiang Cai,
["Coh-Metrix: Analysis of text on cohesion and language"](https://doi.org/10.3758/BF03195564),
Behavior Research Methods, Instruments, & Computers 36(2), 193-202, 2004; and
Graesser, McNamara and Kulikowich (2011, see above). Where these sources leave a
point open, or where this library deviates from them, the definition is ours:

| Index | Definition here | Source, or why |
|---|---|---|
| WRDFRQc | mean base-10 logarithm of the content words' frequency per million | the book (ch. 4) describes the raw frequency; Graesser et al. (2004, p. 197) argue for the logarithm (reading time falls linearly with log frequency), and WRDFRQa and WRDFRQmc are logarithms in the book too |
| RDL2 | Coh-Metrix L2 Readability from the content word overlap of adjacent sentences (CRFCWO1), their syntactic similarity (SYNSTRUTa) and the word frequency as WRDFRQc (log mean over content words) | the frequency term deviates from the book's formula 5.1 (WRDFRQmc) and follows Scott A. Crossley, Jerry Greenfield and Danielle S. McNamara, ["Assessing Text Readability Using Cognitively Based Indices"](https://doi.org/10.1002/j.1545-7249.2008.tb00142.x), TESOL Quarterly 42(3), 475-493, 2008, and Scott A. Crossley, David B. Allen and Danielle S. McNamara, ["Text readability and intuitive simplification: A comparison of readability formulas"](https://scholarspace.manoa.hawaii.edu/items/fc754b04-a1ef-4176-885e-e4389a3a27e0/full), Reading in a Foreign Language 23(1), 84-101, 2011 (p. 91: the adjacent-sentence syntactic similarity) |
| SYNNP | per noun chunk the words that depend directly on the chunk's head, without punctuation; the mean over all chunks ("the lovely little girl" 3, "a very big dog" 2, "the old man's house" 1) | Graesser et al. (2004, p. 198): "A modifier is an optional element describing the property of the head of a phrase", "the lovely little girl" has three modifiers; the noun chunks and the rule beyond the example are ours |
| SYNLE | English: the words before the lexical verb of the main clause (in a copula clause the copula); German: before the finite verb | English as in Graesser, McNamara and Kulikowich (2011, p. 226: 16 words before "enrolled", the auxiliary "were" among them); German is our analogy, so that verb-final word order does not change what the index measures |
| LSAGN, LSAGNd | the first sentence enters the mean as 0 | without prior text the given part is 0, so G/(N+G) = 0 (the book, ch. 4). Each text contributes one 0, so the mean depends on the number of sentences (about 1/n); Maxim Konca measured rho .71 with the sentence count (.36 with the first sentence skipped), not verified by us |
| SMTEMP | tense and aspect repetition between adjacent sentences. German, following the TMV annotator (Anita Ramm, Sharid Loáiciga, Annemarie Friedrich and Alexander Fraser, ["Annotating tense, mood and voice for English, French and German"](https://aclanthology.org/P17-4001/), ACL 2017 System Demonstrations, Table 3): "würde" + infinitive future; Konjunktiv II the tense of its form (present; as a perfect, past); Perfekt completed. English: would/should/could/might conditional | the book names only tense (past, present, future) and aspect (in progress, completed); German has no conditional tense in TMV |
| SMINTEr | the intentional particles are purpose clauses on the parse: an adverbial clause (`advcl`) whose head has the mark "to" and VerbForm=Inf (English) or "um" (German, um … zu), or the finite mark "so that", "in order that", "lest" (English) or "damit", "auf dass" (German); not when its governor is a degree word or has one (too / enough, zu / genug: "too heavy to lift"); one per clause. Divided by the intentional verbs plus 1 | from coh-metrix_resurrection 0.6.2-py. Fixed phrases (in order (not) to, so as (not) to, in order that, lest) find 5–8 % of the purpose clauses in English GUM; they are counted only for input without a parse. Maxim Konca's gold checks of the rule: English GUM test with Stanza precision .72 / recall .70, German Potsdam Commentary Corpus .97 / .82, 30 hand-counted excerpts .73 / .85 (English) and .92 / .85 (German) |
| DRGERUND | English: every -ing verb form (Penn tag VBG); not emitted for German | the book, ch. 4: "in its -ing form"; German has no gerund |
| WRDPOLc, WRDHYP* (German) | a lemma not in GermaNet is looked up in its old spelling, then as the head of a compound | our approximation (from Coh-Metrix 0.4.0-py) |
| DESWLsy (German) | the vowel-nucleus rule (see "Syllable counts") | from Coh-Metrix 0.4.0-py; its evaluation is Maxim Konca's, not verified by us |

## Result semantics

`0.0` is returned only when an actual calculation was possible and its result
is zero. If an index lacks required words, sentences, paragraphs, annotation
information, vectors, a valid comparison pair, a non-zero denominator, or a
required lexical resource, its value is `None` with an `error`.

Some resource-backed indices use available-case evaluation: uncovered items
are excluded and a value is calculated from the remaining valid observations.
If too few valid observations remain, the result is `None`.

Indices that are always `None` for a language are not emitted (label rule 9):
the Wiener Sachtextformel `RDWSTF1_ext` to `RDWSTF4_ext` for English (a German
formula) and `DRGERUND` for German.

## Index labels

Every record carries three labels. Follow the rules below when adding or
changing an index.

| Field | Meaning | Unique per output |
|---|---|---|
| `label_v3` | **Public label.** The Coh-Metrix 3.0 label (Appendix A of the book), or `<NAME>_ext` for indices Coh-Metrix 3.0 does not have. Identical for all languages. | Yes |
| `label_ttlab` | **Internal label.** The public label plus groups naming the method and every resource the value depends on for this document, e.g. `WRDPOLc_GN`. May differ between languages and documents. | Yes |
| `label_v2` | Coh-Metrix 2.0 label from the same table, as a reference; `n/a` where the table has none, `None` for project-only indices. | No |

`CohMetrix.catalog()` lists every record with its public label, internal label
per language and comparability.

### Rules

1. **Public label.** The V3 label exactly as in Coh-Metrix 3.0. The only
   suffix is `_ext` (lowercase), for project-only indices: `index` 1001 and
   above, `label_v2` `None`. Example: `RDFOG_ext`.
2. **Internal label.** Always the public label plus zero or more groups:
   `<public>[_<GROUP>...]`. Indices without any resource have no groups
   (`DESWC`).
3. **Groups** are written like Coh-Metrix labels: an uppercase core with an
   optional lowercase variant (`SPACYlg`, `CLEARtr`, `LLMlist`), without
   underscores or hyphens. The method comes first (`REFIT`, `EMB`), then the
   data the value depends on, in input order (`SMCAUSvp_WN_LLMlist`: verbs,
   then particles).
4. **Name every resource**, including the original one (English `WN`,
   `MRC`): every lexicon, list, corpus, model or library the value depends
   on. Preprocessing (sentence boundaries, tokens, lemmas, POS, morphology,
   dependencies, noun chunks, Pyphen syllable counts) is not named. Exception:
   dependency relations mapped to UD by this library (`TIGERmap`,
   `CLEARNLPmap`, see [Best effort without UD](#best-effort-without-ud)).
5. **No language codes.** Where the resource differs by language, its name
   says so (`WN`/`GN`, `CLEAR`/`CLEARtr`, `MRC`/`MRCtr`). Resources of the same
   kind (`LLMlist`, `WIKI`, `TEXTSTAT`) get the same name in every language;
   the document language is in the input. How a library handles each language
   is part of the library (see [Readability formulas and textstat](#readability-formulas-and-textstat)).
6. **No model names, no resource versions.** For spaCy vectors only the model
   size goes into the label (`SPACYsm`, `SPACYmd`, `SPACYlg`, `SPACYtrf`). A
   new version of a resource (SUBTLEX, Wikipedia sample, LLM list, MRC
   translation) bumps the index `version`, not the label. Exception: the name
   of the token vectors is chosen by the tool or user that wrote them (see
   [Vectors](#vectors)).
7. **What was used at runtime.** If a fallback is used, the internal label
   names it. Example: without GermaNet, the German causal/intentional verb
   inventories use seed lists: `SMCAUSv_SEEDlist` instead of `SMCAUSv_GN`.
   Likewise for the other resources: without DiMLex the connectives use
   LLM-generated lists (`CNCAll_LLMlist`), without SUBTLEX the Wikipedia
   samples (`WRDFRQc_WIKI`), without the native norms MRC (`WRDAOAc_MRC`). A
   fallback is computed only if the main record's resource is missing, and then
   replaces it (one record per index); with `all_records` it is also computed
   next to the main record.
8. **Derived indices** (RDL2, PC*) name the resources of their inputs
   (`RDL2_SUBTLEX`).
9. **No placeholders.** If the original resource is unavailable, emit only the
   substitute, under the original V3 label. Never emit a record that is always
   `None` just to occupy the original label. Example: there is no CELEX
   `WRDFRQc`; `WRDFRQc` is the SUBTLEX record (`WRDFRQc_SUBTLEX`).

### Groups

| Group | Kind | Meaning |
|---|---|---|
| `REFIT` | method | Model fitted again on another reference corpus (Text Easability PCA) |
| `EMB` | method | Vector space instead of the TASA LSA space |
| `TIGERmap` | method | Dependency relations mapped from TIGER to UD (spaCy German, best effort) |
| `CLEARNLPmap` | method | Dependency relations mapped from ClearNLP to UD (spaCy English, best effort) |
| `REFa` | data | Reference corpus A (English): 9 registers × 1,000 passages of 250-350 words; reference corpus of the English Text Easability model |
| `REFv1` | data | Reference corpus v1 (German): 9 registers × 1,000 passages of 250-350 words; reference corpus of the German Text Easability model |
| `CLEAR` | data | CLEAR corpus, reference corpus of the English CLEAR Text Easability model (variant) |
| `CLEARtr` | data | CLEAR translated into German, reference corpus of the German CLEAR model (variant) |
| `SPACYxx` | data | spaCy token vectors from a model of size `xx` (`sm`, `md`, `lg`, `trf`); `SPACY` if unknown; other token vectors: their name (see [Vectors](#vectors)) |
| `DIMLEX` | data | DiMLex, lexicon of German discourse connectives |
| `DIMLEXeng` | data | DiMLex-Eng, lexicon of English discourse connectives |
| `GUM` | data | How often ambiguous English adverbs are connectives, counted on the GUM corpus (`gum_weights_en.csv`) |
| `LLMlist` | data | Word list generated with an LLM |
| `WN` | data | Princeton WordNet |
| `GN` | data | GermaNet |
| `SEEDlist` | data | Hand-written seed list (fallback without GermaNet) |
| `MRC` | data | MRC Psycholinguistic Database |
| `MRCtr` | data | MRC translated into German |
| `KUPERMAN` | data | English age-of-acquisition norms (Kuperman et al.) |
| `BIRCHENOUGH` | data | German age-of-acquisition norms (Birchenough et al.) |
| `BRYSBAERT` | data | English concreteness norms (Brysbaert et al.) |
| `KOEPER` | data | German concreteness and imageability norms (Köper & Schulte im Walde) |
| `SUBTLEX` | data | Word frequencies from film subtitles (SUBTLEX-US, SUBTLEX-DE) instead of CELEX |
| `WIKI` | data | Word frequencies from a Wikipedia sample instead of CELEX |
| `TEXTSTAT` | data | Computed with the textstat library |
| `TEXTSTATlist` | data | The easy-word list of the textstat library, in the formula of this library |

### Labels and comparability

The internal label names what was used, but not whether the value is
comparable to Coh-Metrix 3.0. That is the comparability column, per language
(also returned by `CohMetrix.catalog()`):

| Value | Meaning |
|---|---|
| `original` | Same method and resource as Coh-Metrix 3.0; differences come only from preprocessing |
| `counterpart` | The language's counterpart of the original resource or formula (GermaNet, Amstad) |
| `translated` | The original resource, translated |
| `corpus` | Another corpus than the original (Wikipedia instead of CELEX) |
| `llmlist` | A word list generated with an LLM instead of the original list |
| `emb` | Another vector space than the TASA LSA space |
| `refit` | The model fitted again on another reference corpus |
| `seedlist` | A hand-written fallback list |
| `ext` | Not in Coh-Metrix 3.0 |

German values are never directly comparable to English norms, also where the
column says `original`.

The main record of each index comes first. A **fallback** (rows "... fallback")
is computed only if a resource of the main record is missing, and then replaces
it; with `all_records` it is also computed next to the main record. A
**variant** (another method or model: the textstat library, the CLEAR models)
is an additional record, selected like any internal label (e.g.
`exclude="*_TEXTSTAT"`). `CohMetrix.catalog()` gives each record's `kind`
(`main`, `fallback`, `variant`). German labels with `GN` need GermaNet; without
it the verb inventories use the seed lists (`SEEDlist`), and SMTEMP drops `GN`.

| Indices | Public | Internal EN | Internal DE | Comparable EN | Comparable DE |
|---|---|---|---|---|---|
| DES*, CRF*, LD*, SYN*, DR* except DRNEG, WRDNOUN ... WRDPRP3p | V3 | same as public | same as public | original | original |
| PC* (16): models `refa-en-rr-gn-cr5` / `refv1-ud-rr-cr5` | `PCNARz` | `PCNARz_REFIT_REFa` | `PCNARz_REFIT_REFv1` | refit | refit |
| ... variant: models fitted on CLEAR / translated CLEAR | | `PCNARz_REFIT_CLEAR` | `PCNARz_REFIT_CLEARtr` | refit | refit |
| LSA* (8), SMCAUSlsa | `LSASS1` | `LSASS1_EMB_SPACYlg` | `LSASS1_EMB_SPACYlg` | emb | emb |
| CNC* (9) | `CNCAll` | `CNCAll_DIMLEXeng_GUM` | `CNCAll_DIMLEX` | counterpart | counterpart |
| ... fallback (without DiMLex / DiMLex-Eng) | | `CNCAll_LLMlist` | `CNCAll_LLMlist` | llmlist | llmlist |
| SMCAUSv, SMINTEp | `SMCAUSv` | `SMCAUSv_WN` | `SMCAUSv_GN` / `SMCAUSv_SEEDlist` | original | counterpart |
| SMCAUSvp, SMCAUSr | `SMCAUSvp` | `SMCAUSvp_WN_DIMLEXeng_GUM` | `SMCAUSvp_GN_DIMLEX` / `SMCAUSvp_SEEDlist_DIMLEX` | counterpart | counterpart |
| ... fallback (without DiMLex / DiMLex-Eng) | | `SMCAUSvp_WN_LLMlist` | `SMCAUSvp_GN_LLMlist` / `SMCAUSvp_SEEDlist_LLMlist` | llmlist | counterpart, llmlist |
| SMINTEr (purpose clauses on the parse) | `SMINTEr` | `SMINTEr_WN` | `SMINTEr_GN` / `SMINTEr_SEEDlist` | original | counterpart |
| SMCAUSwn, WRDPOLc, WRDHYPn/v/nv | `WRDPOLc` | `WRDPOLc_WN` | `WRDPOLc_GN` | original | counterpart |
| SMTEMP | `SMTEMP` | `SMTEMP_LLMlist` | `SMTEMP_LLMlist_GN` / `SMTEMP_LLMlist` | llmlist | llmlist |
| DRNEG | `DRNEG` | `DRNEG_LLMlist` | `DRNEG_LLMlist` | llmlist | llmlist |
| WRDFRQc, WRDFRQa, WRDFRQmc | `WRDFRQc` | `WRDFRQc_SUBTLEX` | `WRDFRQc_SUBTLEX` | corpus | corpus |
| ... fallback (without SUBTLEX) | | `WRDFRQc_WIKI` | `WRDFRQc_WIKI` | corpus | corpus |
| WRDAOAc | `WRDAOAc` | `WRDAOAc_KUPERMAN` | `WRDAOAc_BIRCHENOUGH` | counterpart | counterpart |
| ... fallback (without the Kuperman / Birchenough norms) | | `WRDAOAc_MRC` | `WRDAOAc_MRCtr` | original | translated |
| WRDCNCc | `WRDCNCc` | `WRDCNCc_BRYSBAERT` | `WRDCNCc_KOEPER` | counterpart | counterpart |
| ... fallback (without the Brysbaert / Köper norms) | | `WRDCNCc_MRC` | `WRDCNCc_MRCtr` | original | translated |
| WRDIMGc | `WRDIMGc` | `WRDIMGc_MRC` | `WRDIMGc_KOEPER` | original | counterpart |
| ... fallback (German only, without the Köper norms) | | | `WRDIMGc_MRCtr` | | translated |
| WRDFAMc, WRDMEAc | `WRDFAMc` | `WRDFAMc_MRC` | `WRDFAMc_MRCtr` | original | translated |
| RDFRE | `RDFRE` | `RDFRE` | `RDFRE` | original | counterpart |
| RDFKGL | `RDFKGL` | `RDFKGL` | `RDFKGL` | original | original |
| RDSMOG, RDARI, RDCLI, RDLW, RDWSTF1-4 (all `_ext`) | `RDSMOG_ext` | `RDSMOG_ext` | `RDSMOG_ext` | ext | ext |
| RDFOG, RDDCRS, RDSPACHE (`_ext`; difficult words from textstat's easy-word list) | `RDFOG_ext` | `RDFOG_ext_TEXTSTATlist` | `RDFOG_ext_TEXTSTATlist` | ext | ext |
| ... variant of every RD* above: the textstat library | | `RDFRE_TEXTSTAT`, `RDFOG_ext_TEXTSTAT` | `RDFRE_TEXTSTAT`, `RDFOG_ext_TEXTSTAT` | as the main record | as the main record |
| RDL2 | `RDL2` | `RDL2_SUBTLEX` | `RDL2_SUBTLEX` | corpus | corpus |
| ... fallback (without SUBTLEX) | | `RDL2_WIKI` | `RDL2_WIKI` | corpus | corpus |

Rows with several indices show the first one; the others follow the same
pattern (`LSAGNd_EMB_SPACYlg`, `CNCCaus_DIMLEX`, `WRDHYPv_GN`, ...). Not
emitted (rule 9): DRGERUND for German (no gerund in German), RDWSTF1-4 for
English (a German formula). The records that read the dependency relations get
a mapping group on spaCy input (see [Best effort without UD](#best-effort-without-ud)).

Adding a language changes only internal labels: a French wordnet keeps the
public label `WRDPOLc` and gets a new group, e.g. `WRDPOLc_WOLF`.

### Index version

Every record (an index, its fallback or a variant) has a `version` per language,
starting at `"1.0"` (`CohMetrix.catalog()` lists `version_de` and
`version_en`). It versions the computation of that record, independent of the
package version, so results can be compared record by record across releases.
The languages can differ, e.g. German WRDIMGc uses new norms (`1.0`) while
English WRDIMGc stays MRC (`1.1`). It is bumped in the same change that alters
the value for the same input:

- minor (`1.0` -> `1.1`): values change, the meaning stays, e.g. a bug fix,
  changed `None`/edge-case handling, an updated word list or a new resource
  version (Wikipedia sample, MRC translation, spaCy model);
- major (`1.x` -> `2.0`): the meaning changes, e.g. a different formula,
  unit or resource type, usually together with a label change.

Label renames and refactorings or speedups with identical results do not
change the version.

## Selecting indices

By default all indices are computed. `include` and `exclude` (or the input
fields `include_indices` / `exclude_indices`) select a subset; indices that are
not selected are neither computed nor output:

```python
cm.analyze(document, include=["Descriptive", "LSA"], exclude="DESPC,LSAGN,LSAGNd")
```

Both take names, matched case-insensitively, from least to most specific:

1. `*`: all indices;
2. an index group (the `type_name`, e.g. `Descriptive`, `LSA`, `Word Information`);
3. a prefix of the internal label, ending in `*`: `RDL2*` (RDL2 and
   its variants), `PCNAR*`, `LSAGN*` (LSAGN and LSAGNd), `WRDPOLc_G*`;
4. a public label (`LSAGN`, `RDFOG_ext`);
5. an internal label (`WRDPOLc_GN`, `LSASS1_EMB_SPACYlg`).

A name without `*` is exact: `LSAGN` does not select `LSAGNd`. Prefixes are
matched against the internal label, which starts with the public label, so
`WRDPOLc*` selects polysemy in every language, while `WRDPOLc_G*` or
`WRDPOLc_GN` only match German documents. Public labels and groups select the
same indices in a mixed-language corpus.

For each index, the most specific matching name decides; among prefixes, the
longer one. If the most specific match is in both lists, the index is
excluded. An empty `include` means `*`. Examples:

| `include` | `exclude` | Result |
|---|---|---|
| | | all indices |
| `Descriptive` | `DESPC,DESSC` | Descriptive without DESPC and DESSC |
| | `LSA` | all indices except LSA |
| `DESWC,LSAGN` | | only DESWC and LSAGN |
| `*,DESWC` | `Descriptive` | all except Descriptive, but with DESWC |
| `DESWC` | `Descriptive` | only DESWC |
| `RD*` | `RDL2*` | Readability without RDL2 |
| `Readability` | `*_ext` | all Readability: `*` only works at the end, so `*_ext` is an unknown name (warning) |

Indices computed from other indices (`RDL2`, the Text Easability components)
compute their inputs as well, but the inputs are only output if they are
selected themselves. Unknown names are logged as a warning and ignored; for a
label of the previous scheme (e.g. `LSASS1_spacy`) the warning names the
public label to use. A name that only exists in another language (e.g.
`WRDPOLc_GN` in an English document) selects nothing, without a warning. If
`include` contains only unknown names, nothing is computed.

Skipping indices also skips their shared preprocessing, e.g. the LSA vectors,
connective counts or hypernymy lookups.

## Vectors

The LSA indices and `SMCAUSlsa` use the token vectors (`vector`, `has_vector`
of each token). The name of the vector space goes into the internal label
(`LSASS1_EMB_SPACYlg`). It is set by the input fields:

- `vectors_source: "WordEmbedding"`: `vectors` is the name of the vector space,
  chosen by the tool or user that wrote the vectors (e.g. `SPACYlg`), and
  `vectors_available` all names present, comma-separated. The name must be an
  uppercase name with an optional lowercase variant (`[A-Z][A-Z0-9]*[a-z0-9]*`).
  Without `vectors`, the LSA indices and `SMCAUSlsa` are `None` with an error
  (listing `vectors_available` if there are several).
- otherwise (spaCy token vectors): `vectors` is `SPACY` (default) and
  `vectors_model` the spaCy model that produced the vectors (e.g.
  `de_core_news_lg`); its last part (`sm`, `md`, `lg`, `trf`) is the size in
  the label (`SPACYlg`). Without a model the group is `SPACY` and a warning is
  logged. A size in `vectors` (`SPACYlg`) is only used when `vectors_model` has
  none; if it says otherwise, `vectors_model` wins and a warning is logged.
  Other names are not supported here: the LSA indices are `None` with an error.

The size matters: a spaCy `sm` model has no static word vectors, so spaCy
returns rows of the contextual `doc.tensor` instead. A `trf` model returns no
token vectors at all. If no token of a document has a vector, the LSA indices
and `SMCAUSlsa` are `None` with the error `No token vectors (<group>)`. Single
tokens without a vector (words outside the model's vocabulary) are normal and
are skipped. The Text Easability models were fitted with `SPACYlg` vectors;
with other vectors their components are `None`.

## Cite

If you use this library, please cite:

Daniel Baumartz, Maxim Konca, Alexander Mehler, Mevlüt Bagci, Felix Voll and
Quentin Weinbrenner. (2026). "Coh-Metrix for German: Development, Validation,
and Cross-Linguistic Evaluation of a Multilevel Text Analysis Resource."
arXiv:2612.02824 [cs.CL]. [[arXiv](https://arxiv.org/abs/2612.02824)]

and Coh-Metrix:

Arthur C. Graesser, Danielle S. McNamara, Max M. Louwerse and Zhiqiang Cai.
(2004). "Coh-Metrix: Analysis of text on cohesion and language." Behavior
Research Methods, Instruments, & Computers 36(2), 193-202.
[[DOI](https://doi.org/10.3758/BF03195564)]

Danielle S. McNamara, Arthur C. Graesser, Philip M. McCarthy and Zhiqiang Cai.
(2014). *Automated Evaluation of Text and Discourse with Coh-Metrix.* Cambridge
University Press. [[DOI](https://doi.org/10.1017/CBO9780511894664)]

### BibTeX

```
@misc{Baumartz:et:al:2026,
      title={Coh-Metrix for German: Development, Validation, and Cross-Linguistic Evaluation of a Multilevel Text Analysis Resource},
      author={Daniel Baumartz and Maxim Konca and Alexander Mehler and Mevlüt Bagci and Felix Voll and Quentin Weinbrenner},
      year={2026},
      eprint={2612.02824},
      archivePrefix={arXiv},
      primaryClass={cs.CL},
      url={https://arxiv.org/abs/2612.02824},
}

@article{Graesser:et:al:2004,
  title   = {Coh-Metrix: Analysis of text on cohesion and language},
  author  = {Graesser, Arthur C. and McNamara, Danielle S. and Louwerse, Max M. and Cai, Zhiqiang},
  journal = {Behavior Research Methods, Instruments, {\&} Computers},
  year    = {2004},
  volume  = {36},
  number  = {2},
  pages   = {193--202},
  doi     = {10.3758/BF03195564}
}

@book{McNamara:et:al:2014,
  title     = {Automated Evaluation of Text and Discourse with Coh-Metrix},
  author    = {McNamara, Danielle S. and Graesser, Arthur C. and McCarthy, Philip M. and Cai, Zhiqiang},
  publisher = {Cambridge University Press},
  address   = {Cambridge},
  year      = {2014},
  doi       = {10.1017/CBO9780511894664}
}
```

## License

AGPL-3.0.
