# Go, Rust and Bun development campaign

All 45 scheduled Luna medium attempts ran sequentially. The native runner graded
16 submissions. Two Exordio workers exhausted the shell tool retry allowance before
submission, one on each language. None of the 16 graded native submissions passed
every upstream test. Across the three Bun adaptations, 6
of 27 submissions passed every development check. The tasks have three repetitions
per starter and one native task per language.

## Results

| Task | Starter | Graded | Invalid | Early stop, graded | All pass | Mean score | Mean solve min | Mean weighted tokens |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| case013 | blank | 3 | 0 | 0 | 0 | 23.6% | 3.5 | 119,973 |
| case013 | exordio | 2 | 1 | 0 | 0 | 15.6% | 4.0 | 134,288 |
| case013 | native | 3 | 0 | 0 | 0 | 33.9% | 6.0 | 162,128 |
| case027 | blank | 3 | 0 | 0 | 0 | 11.1% | 3.5 | 139,559 |
| case027 | exordio | 2 | 1 | 0 | 0 | 11.7% | 2.4 | 110,334 |
| case027 | native | 3 | 0 | 0 | 0 | 12.4% | 3.8 | 150,247 |
| membundle | blank | 3 | 0 | 0 | 2 | 71.4% | 2.2 | 79,094 |
| membundle | exordio | 3 | 0 | 0 | 1 | 90.5% | 2.0 | 87,140 |
| membundle | native | 3 | 0 | 0 | 2 | 71.4% | 1.7 | 67,293 |
| pathsel | blank | 3 | 0 | 0 | 0 | 76.2% | 2.1 | 72,010 |
| pathsel | exordio | 3 | 0 | 0 | 0 | 28.6% | 1.9 | 70,652 |
| pathsel | native | 3 | 0 | 0 | 0 | 61.9% | 1.6 | 59,681 |
| prosecheck | blank | 3 | 0 | 0 | 1 | 60.0% | 2.0 | 89,549 |
| prosecheck | exordio | 3 | 0 | 0 | 0 | 53.3% | 2.7 | 98,301 |
| prosecheck | native | 3 | 0 | 0 | 0 | 80.0% | 2.4 | 90,610 |

Native partial scores are fractions of upstream tests passed. Bun scores are
fractions of public development checks passed. Each row averages its graded
attempts. The native starter is go mod init, cargo init or bun init as appropriate.
Weighted tokens count cached input at 0.1, uncached input at 1 and output at 5.
This campaign recorded 9,582,479 raw native and 7,646,364 raw Bun tokens. The native
total includes partial usage from two interrupted workers.

## Failure evidence

- Pathsel Exordio repetition 2 put its built package under
  src/typescript/packages/pathsel. A fresh external consumer at the required
  root passed 0/7 checks. Redirecting only the build and consumer to the
  submitted nested package passed 6/7 on replay. The projection check still
  failed. This isolates a package-location effect on that submission.
- All nine Pathsel submissions failed the array projection check. Two could
  not be imported from the required consumer location. The other seven
  returned null or threw an error. Fixing packaging alone would leave a
  language-semantics problem.
- Six Prosecheck submissions printed the upstream detect.py help spelling.
  Two lacked the detector at the adapted TypeScript entry point. One printed
  the specified detect.ts usage line. The prompt supplied an adaptation
  followed by verbatim upstream documents. This conflict is a plausible
  contributor to errors across starters.
- Both ungraded native runs passed a file path to the shell tool and exhausted
  its retry allowance. Excluding them from the partial-score means makes the
  Exordio means conditional on reaching the judge.

## Reproduction and limits

The native manifest digest is
`4b60f2dc5728d96defa66a1d746787204f765cf0a2002caa00928c289b8a3b57`.
The Bun manifest digest is
`997315db425c1ad7928dc4cba51ce104b2648d48990a99a6bfb5481c7d5cff7b`.
Run bench.language_report with both campaign directories to reproduce the
table. Native submission directories were archived losslessly and verified
with tar compare before reclaiming disk. Bun retains each submission archive,
usage and worker transcript. The separate worker and judge use offline
containers. The public development checks sample five to seven behaviors per
task. These runs do not establish compliance with every PRD requirement or
generalization to unseen tasks. Membundle's public task family had already
been examined for the Go campaign.
