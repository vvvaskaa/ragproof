# RagProof

**How far can you trust corporate RAG?** RAG is a program that finds the right places in a company's documents, reads them
and writes an answer. I built such a system over 10,000 documents of an invented Spanish wholesaler, asked it 2,600
questions whose right answers are known in advance, and found the stage at which every failure happened.

**Website: [vvvaskaa.github.io/ragproof](https://vvvaskaa.github.io/ragproof/)**
(Spanish: [`/es/`](https://vvvaskaa.github.io/ragproof/es/), Russian: [`/ru/`](https://vvvaskaa.github.io/ragproof/ru/)).

| | English | Español | Русский |
|---|---|---|---|
| Full report, PDF | [report-en](docs/report/report-en.pdf) | [report-es](docs/es/report/report-es.pdf) | [report-ru](docs/ru/report/report-ru.pdf) |
| Short version, PDF | [summary-en](docs/summary/summary-en.pdf) | [summary-es](docs/es/summary/summary-es.pdf) | [summary-ru](docs/ru/summary/summary-ru.pdf) |

## What came out

| How the system answered | Questions | Share |
|---|--:|--:|
| Fully correct: gave the right answer, or correctly said that there is none | 2,544 | 97.85% |
| Correct, but a detail is inexact | 14 | 0.54% |
| Right value, but hedged: says the exact document does not exist | 18 | 0.69% |
| False refusal: said there was no answer, though there is one | 23 | 0.88% |
| Wrong value | 1 | 0.04% |
| **All questions** | **2,600** | **100%** |

The last three rows before the total are the 42 failures. A thousand questions cost $2.91; with the first version of the
system they cost $7.66.

- **Most failures were built in before the first question was asked.** 28 of the 42 come from the way the documents were
  prepared for the search: 25 times the text was cut in a bad place, and 3 times part of the client's name was missing
  from the note at the top of a passage. In 10 cases the right passage did not reach Claude Haiku, the language model that
  writes the answer. In 4 Haiku had everything it needed and made the mistake itself.
- **The first figure was 99.7%.** It had been added up from answers obtained under two different instructions, with a second
  attempt for failed questions, and it counted hedged answers as correct. The report goes from that figure to 97.85% step
  by step. Almost all of the difference comes from stricter counting: the second version has seven fewer correct answers
  than the first by the same rules.
- **Most of the money went on the reranker,** the model that picks the best passages out of those found: 81% of the cost of
  the first version. Now it reads the best 75 passages instead of two full lists, and it is not needed at all when a
  question names exactly one document number and no product. That is how the cost fell by 62%.

## What is here

| Path | What |
|---|---|
| `docs/` | The website and the PDFs in three languages |
| `data/results-2600.csv` | One row per question: text, kind of document, path, outcome, cause of failure, tokens, calculated cost |
| `data/metrics.json` | The totals behind every chart |
| `data/reproduce.py` | Recounts the main figures of the report from the CSV and stops if one differs |
| `scripts/charts/build_charts.py` | Draws the charts from `metrics.json` |
| `assets/diagrams/*.mmd` | Mermaid sources of the diagrams |

## Reproducing

Python 3.12 or newer, no packages, no API keys:

```bash
python data/reproduce.py
python scripts/charts/build_charts.py
```

The documents, their generator and the code of the system itself are not published. You can recompute the conclusions from
the results, not regenerate the answers.

## Columns of `results-2600.csv`

| Column | Meaning |
|---|---|
| `id`, `set` | question id; `tuning` or `new` |
| `question_language`, `document_language`, `document_kind` | languages (`mix` = both in one document) and kind of document |
| `fact_type`, `template` | kind of fact and wording template; the confidence intervals resample whole groups of these |
| `answerable` | 1 if the documents contain the answer |
| `path` | `direct` (the whole document found by its number, no search and no reranker) or `normal` |
| `outcome` | `fully_correct`, `correct_refusal`, `correct_inexact_detail`, `correct_with_doubt` (“right value, but hedged” in the report), `false_refusal`, `wrong` |
| `cause` | the stage at which the failure happened: `chunking` (document preparation: 25 bad cuts, 3 the header rule), `retrieval` (search and reranker) or `model` (Haiku); empty when nothing failed |
| `candidates`, `value_in_candidates`, `value_in_context` | passages scored by the reranker; whether the value was among them and in the text given to Haiku |
| `rerank_tokens`, `input_tokens`, `output_tokens`, `haiku_cost_batch_usd` | measured tokens; answer cost at the batch price (live price is double) |
| `claim_not_found` | 1 if the judge found a claim without support in the text |
| `asked_again_in_089` | 1 for the 313 corrected questions, which were asked again; the other 2,287 answers come from the full run of the second version |
| `v1_*`, `v2_*` | grades of the first judge for the first and the second version, soft and strict count. For the 313 corrected questions they refer to the earlier wording, and for complaints to the earlier reference answer |

`v2_judge_accepted` adds up to 2,578. The report gives 2,579, because one answer the judge had rejected was accepted after
reading it next to the contract (case 3).

## Limits

The company, its documents and its people are invented; any match with a real name is a coincidence. Each question asks
for one specific fact and was composed by a program from a template. The system was improved on these same questions, so
judging its final version independently would take new ones. The cost is calculated from the volume of text and the price
lists of December 2026. The report has a chapter on what this study does not prove.

## What comes next

The study is finished, but the work is not. I started by asking whether a system like this can be trusted, and ended
up seeing where it loses answers and why. Most often that happens before the first question is asked. Now I know where
to begin, and I am continuing to develop my own core, this time in a closed project.

## Author and licence

[Vasilii Danilin](https://www.linkedin.com/in/vasilii-danilin-0970a72aa), AI Engineer. I came to this subject from the
business side: a search like this saves people time, as long as its answers can be trusted. My previous study:
[DocProof](https://vvvaskaa.github.io/docproof/).

Code: MIT (`LICENSE`). Text, figures and data: CC BY 4.0 (`LICENSE-docs.md`).
