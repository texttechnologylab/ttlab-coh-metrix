# Licences of the resources of ttlab-coh-metrix

The code is under the AGPL-3.0 (repository `LICENSE`). The files below are separate works that keep their own licences; the
AGPL does not extend to them.

## In the package

| file | source | licence |
|---|---|---|
| `mrc_psycholinguistic_database_de.csv` | German translation of the MRC Psycholinguistic Database (Coltheart 1981; Wilson 1988; Oxford Text Archive item 1054) by the Text Technology Lab, an adaptation of it | CC BY-NC-SA 3.0, as its source |
| `word_frequencies_{de,en}_*wiki-20220301-sample10000.csv` | word counts from Wikipedia samples | derived from Wikipedia, CC BY-SA |
| `gum_weights_en.csv` | how often 22 ambiguous English adverbs are connectives, counted on the GUM corpus annotations (Zeldes 2017) | GUM annotations CC BY 4.0; cite GUM |
| `easability/text_easability_*_ref*.json` | Text Easability models fitted on the reference corpora of coh-metrix_resurrection | as this repository |
| `depedit/clearnlp_additions.ini` | this library (ClearNLP labels that Stanford Dependencies does not have) | AGPL-3.0 |

## Downloaded by the user (`ttlab-coh-metrix download`)

Not in the package; fetched from their sources into the user's folder: the English MRC Psycholinguistic Database (CC BY-NC-SA
3.0), the NLTK data (Princeton WordNet 3.0: WordNet 3.0 licence; Open Multilingual Wordnet 1.4: the licences listed in the OMW
archive; CMU Pronouncing Dictionary: BSD-style, Carnegie Mellon University), DepEdit's `stan2uni.ini` (Apache-2.0,
https://github.com/amir-zeldes/depedit), DiMLex and DiMLex-Eng (CC BY-NC-SA 4.0), the Köper & Schulte im Walde affective
norms (CC BY-NC-SA 4.0), and the lists without a licence for redistribution: SUBTLEX-DE, SUBTLEX-US, the Birchenough et al.
(2016) and Kuperman et al. (2012) age-of-acquisition norms, the Brysbaert et al. (2014) concreteness norms.

## Supplied by the user

GermaNet (academic licence, no redistribution): `Settings(germanet_path=...)`.

Licence check of 2026-11-02 (not legal advice).
