"""Curated course packs used by the mock AI.

A pack describes one unit: its concepts, prerequisites, the questions Sam
asks, the rubric the evaluator scores against, and known misconceptions.
The MVP ships one pack (intro statistics, hypothesis testing), matching the
launch wedge in MVP.md. Materials that don't match a pack fall back to a
generic concept extractor and rubric (see mock_ai.py).

Rubric notes, per concept:
- comprehension: groups of synonyms. Each group the student covers counts.
- application: words that show the idea used on a concrete case.
- reasoning: words for the correct direction of a "what if" change, plus
  words that signal the wrong direction.
- Transfer is generic: an example outside the course's stock contexts.
"""

STOCK_CONTEXTS = ["coin", "coins", "dice", "die roll", "deck of cards", "playing cards", "marbles", "urn"]

STATS_HYPOTHESIS = {
    "key": "stats-hypothesis",
    "subject": "Statistics",
    "unit": "Hypothesis testing",
    "groups": ["Foundations", "Setting up", "Deciding", "Errors", "Connecting"],
    "concepts": [
        {
            "key": "sampling-distributions",
            "name": "Sampling distributions",
            "group": 0,
            "prereqs": [],
            "aliases": ["sampling distribution"],
            "summary": "The distribution of a statistic, like the sample mean, across all possible samples of the same size.",
            "questions": [
                ("define", "Define it in your own words", "What's a sampling distribution? Is it the same as the distribution of my data?"),
                ("distinguish", "Tell it apart from the data's distribution", "So if I take one sample of 50 students, is that a sampling distribution?"),
                ("apply", "Use it in a new, real example", "Can you give me an example from real life, not coins or dice?"),
                ("whatif", "What a bigger sample changes", "What happens to the sampling distribution if each sample has 400 people instead of 50?"),
                ("transfer", "Why it matters for tests", "Why would we even need this to decide if a result is surprising?"),
            ],
            "comprehension": [["statistic", "sample mean", "mean", "proportion"], ["many samples", "all possible samples", "every sample", "repeated", "again and again", "lots of samples"], ["same size", "size n", "sample size"]],
            "application": ["sample", "average", "mean", "survey", "students", "measure"],
            "reasoning": {"right": ["narrower", "less spread", "smaller spread", "tighter", "less variable", "smaller standard error", "concentrat"], "wrong": ["wider", "more spread", "same spread", "doesn't change"]},
            "misconceptions": [
                {"key": "one-sample-is-sampling-dist", "label": "One sample is a sampling distribution", "patterns": [r"\b(one|a single|that) sample is (a|the) sampling distribution", r"\byes,? (it is|that's)"], "probe": "Wait, so one sample is already the whole sampling distribution?"},
            ],
        },
        {
            "key": "standard-error",
            "name": "Standard error",
            "group": 0,
            "prereqs": ["sampling-distributions"],
            "aliases": ["standard error", "se ="],
            "summary": "The standard deviation of a statistic's sampling distribution. It shrinks as the sample size grows.",
            "questions": [
                ("define", "Define it in your own words", "What is the standard error actually measuring?"),
                ("distinguish", "Tell it apart from standard deviation", "Isn't that just the standard deviation of my data?"),
                ("apply", "Use it in a new, real example", "Can you walk me through it with a real example?"),
                ("whatif", "What a bigger sample changes", "If I quadruple my sample size, what happens to the standard error?"),
                ("transfer", "Why it matters for tests", "Why does a test statistic divide by it?"),
            ],
            "comprehension": [["standard deviation", "spread", "variability"], ["sampling distribution", "statistic", "sample mean", "estimate"], ["sample size", "n", "square root"]],
            "application": ["sample", "mean", "divide", "sqrt", "square root", "students", "measure"],
            "reasoning": {"right": ["half", "halves", "smaller", "decrease", "shrinks", "goes down"], "wrong": ["bigger", "larger", "increase", "same", "doesn't change"]},
            "misconceptions": [
                {"key": "se-equals-sd", "label": "Standard error is the data's standard deviation", "patterns": [r"\b(yes|yeah)\b.*standard deviation", r"same (thing )?as (the )?standard deviation"], "probe": "Hmm, so the standard error and the standard deviation of my data are the same number?"},
            ],
        },
        {
            "key": "hypotheses",
            "name": "Null & alternative hypotheses",
            "group": 1,
            "prereqs": ["sampling-distributions"],
            "aliases": ["null hypothesis", "alternative hypothesis", "h0", "ha"],
            "summary": "The null hypothesis is the 'nothing is going on' claim we test against. The alternative is what we'd conclude if the data are surprising under the null.",
            "questions": [
                ("define", "Define them in your own words", "What's the difference between the null and the alternative?"),
                ("distinguish", "Tell apart 'fail to reject' and 'accept'", "If we don't reject the null, does that prove it's true?"),
                ("apply", "Use it in a new, real example", "Can you set up both hypotheses for a real study?"),
                ("whatif", "One-sided vs two-sided", "What changes if I only care whether the new method is better, not just different?"),
                ("transfer", "Where it shows up elsewhere", "Where else could you use this kind of setup?"),
            ],
            "comprehension": [["null", "h0", "no effect", "no difference", "nothing"], ["alternative", "ha", "h1", "effect", "difference"], ["assume", "test against", "evidence", "reject"]],
            "application": ["mean", "equals", "=", "greater", "less", "not equal", "study", "drug", "program", "score"],
            "reasoning": {"right": ["one-sided", "one sided", "one-tailed", "greater than", ">", "only one direction"], "wrong": ["two-sided", "same test", "doesn't change"]},
            "misconceptions": [
                {"key": "accept-null", "label": "Failing to reject proves the null", "patterns": [r"\b(proves?|prove) (the null|it)( is)? (true|right)", r"\baccept (the )?null\b", r"\byes,? it('s| is) true"], "probe": "So if we fail to reject, we've shown there's definitely no effect?"},
            ],
        },
        {
            "key": "test-statistics",
            "name": "Test statistics",
            "group": 1,
            "prereqs": ["standard-error", "hypotheses"],
            "aliases": ["test statistic", "z-score", "t statistic", "z statistic", "t-statistic"],
            "summary": "A number that measures how far the sample result is from the null value, in standard errors.",
            "questions": [
                ("define", "Define it in your own words", "What is a test statistic telling me?"),
                ("distinguish", "Tell it apart from the raw difference", "Why not just look at the raw difference between the means?"),
                ("apply", "Use it in a new, real example", "Can you compute or describe one for a real example?"),
                ("whatif", "What a bigger sample changes", "Same difference, bigger sample: what happens to the test statistic?"),
                ("transfer", "Connect it to p-values", "How does that number turn into a p-value?"),
            ],
            "comprehension": [["how far", "distance", "difference", "away from"], ["null", "hypothesized", "h0"], ["standard error", "standard errors", "se", "standardize"]],
            "application": ["=", "divide", "minus", "mean", "z", "t", "score", "study"],
            "reasoning": {"right": ["bigger", "larger", "increase", "further", "grows"], "wrong": ["smaller", "same", "doesn't change", "decrease"]},
            "misconceptions": [],
        },
        {
            "key": "p-values",
            "name": "p-values",
            "group": 2,
            "prereqs": ["test-statistics", "hypotheses"],
            "aliases": ["p-value", "p value", "p-values", "p values"],
            "summary": "The probability, assuming the null hypothesis is true, of a result at least as extreme as the one observed.",
            "questions": [
                ("define", "Define it in your own words", "Okay, I get what a null hypothesis is. But what is a p-value actually telling me?"),
                ("distinguish", "Tell it apart from \"the chance H0 is true\"", "So if I get p = 0.03, there's a 3% chance the null hypothesis is true?"),
                ("apply", "Use it in a new, real example", "Can you give me an example that isn't about coins or dice?"),
                ("whatif", "What a bigger sample changes", "If the effect stays the same but we test way more people, what happens to the p-value?"),
                ("transfer", "What to conclude at α = 0.05", "So with p = 0.03 and α = 0.05, what do we actually conclude?"),
            ],
            "comprehension": [["probability", "chance", "how likely", "percent", "%"], ["assum", "if the null", "null were true", "null is true", "under the null"], ["at least as extreme", "as extreme", "this extreme", "or more extreme", "this big"]],
            "application": ["p =", "p=", "0.0", "%", "program", "study", "drug", "school", "test"],
            "reasoning": {"right": ["smaller", "lower", "decrease", "goes down", "shrinks", "drops"], "wrong": ["stay the same", "stays the same", "same no matter", "doesn't change", "does not change", "bigger", "larger", "increase"]},
            "misconceptions": [
                {"key": "p-is-prob-null", "label": "p is the chance the null is true", "patterns": [r"\b(chance|probability) (that )?the null( hypothesis)? is (true|right|correct)", r"\b(yes|yeah|right)\b.{0,40}(chance|probability).{0,20}null"], "probe": "Hmm, so p is the chance the null is true?"},
                {"key": "n-doesnt-affect-p", "label": "Sample size doesn't affect p", "patterns": [r"(p-?value|it) (should )?stays? the same", r"same no matter how many", r"(sample size|more people|bigger sample) (doesn't|does not|won't) (change|affect|matter)"], "probe": "Really? Even with ten times as many people?"},
            ],
        },
        {
            "key": "significance-level",
            "name": "Significance level α",
            "group": 2,
            "prereqs": ["p-values"],
            "aliases": ["significance level", "alpha", "α"],
            "summary": "The cutoff chosen before the test. We reject the null when p ≤ α. It's also the Type I error rate we accept.",
            "questions": [
                ("define", "Define it in your own words", "What is α and who decides it?"),
                ("distinguish", "Tell it apart from the p-value", "Aren't α and the p-value the same thing?"),
                ("apply", "Use it in a new, real example", "Walk me through a decision with a real example."),
                ("whatif", "What a stricter α changes", "What happens if we use α = 0.01 instead of 0.05?"),
                ("transfer", "Why pick it in advance", "Why do we have to pick α before seeing the data?"),
            ],
            "comprehension": [["cutoff", "threshold", "line", "bar"], ["before", "in advance", "beforehand", "chosen", "pick"], ["reject", "p ≤", "p <", "p less than", "compare"]],
            "application": ["0.05", "0.01", "reject", "fail to reject", "p ="],
            "reasoning": {"right": ["harder to reject", "fewer rejections", "less likely to reject", "fewer type i", "stricter", "more evidence"], "wrong": ["easier to reject", "more likely to reject"]},
            "misconceptions": [
                {"key": "alpha-equals-p", "label": "α and p are the same thing", "patterns": [r"\b(yes|yeah)\b.{0,30}same", r"\balpha is the p-?value\b"], "probe": "So α is just another name for the p-value?"},
            ],
        },
        {
            "key": "type-errors",
            "name": "Type I & II errors",
            "group": 3,
            "prereqs": ["significance-level"],
            "aliases": ["type i error", "type ii error", "type 1 error", "type 2 error", "false positive", "false negative"],
            "summary": "A Type I error rejects a true null (false positive). A Type II error fails to reject a false null (false negative).",
            "questions": [
                ("define", "Define both in your own words", "What's the difference between a Type I and a Type II error?"),
                ("distinguish", "Tell apart which one α controls", "Which error does α control?"),
                ("apply", "Use them in a new, real example", "Give me a real example where each error would matter."),
                ("whatif", "The trade-off", "If I lower α to avoid Type I errors, what happens to Type II errors?"),
                ("transfer", "Which is worse, and when", "When would a Type II error be the worse mistake?"),
            ],
            "comprehension": [["type i", "type 1", "false positive"], ["type ii", "type 2", "false negative"], ["reject", "true null", "false null", "miss"]],
            "application": ["test", "drug", "covid", "alarm", "court", "guilty", "disease", "screen"],
            "reasoning": {"right": ["more type ii", "increase", "go up", "more likely to miss", "trade-off", "tradeoff"], "wrong": ["decrease both", "fewer type ii", "no effect"]},
            "misconceptions": [],
        },
        {
            "key": "power",
            "name": "Power",
            "group": 3,
            "prereqs": ["type-errors", "standard-error"],
            "aliases": ["power"],
            "summary": "The probability that a test rejects the null when a real effect exists. Power = 1 − P(Type II error).",
            "questions": [
                ("define", "Define it in your own words", "What does it mean for a test to have high power?"),
                ("distinguish", "Tell it apart from α", "Is power just 1 minus α?"),
                ("apply", "Use it in a new, real example", "Give me a real study where low power would be a problem."),
                ("whatif", "What a bigger sample changes", "How does a bigger sample change power?"),
                ("transfer", "Planning a study", "How would you use power when planning a study?"),
            ],
            "comprehension": [["probability", "chance", "likely"], ["reject", "detect", "find"], ["real effect", "false null", "effect exists", "actually"]],
            "application": ["study", "sample", "trial", "participants", "effect"],
            "reasoning": {"right": ["increase", "higher", "more power", "goes up"], "wrong": ["decrease", "lower", "less power", "same"]},
            "misconceptions": [
                {"key": "power-is-1-minus-alpha", "label": "Power is 1 − α", "patterns": [r"\b1 ?- ?(alpha|α)\b", r"\b(yes|yeah)\b.{0,20}1 minus"], "probe": "So power is just 1 minus α?"},
            ],
        },
        {
            "key": "ci-and-tests",
            "name": "Confidence intervals ↔ tests",
            "group": 4,
            "prereqs": ["significance-level", "standard-error"],
            "aliases": ["confidence interval"],
            "summary": "A two-sided test at level α rejects H0 exactly when the null value falls outside the (1 − α) confidence interval.",
            "questions": [
                ("define", "Define the link in your own words", "How is a 95% confidence interval connected to a test?"),
                ("distinguish", "Tell apart what the 95% means", "Does a 95% interval mean there's a 95% chance the true mean is inside it?"),
                ("apply", "Use it in a new, real example", "Use an interval to make a decision in a real example."),
                ("whatif", "What a bigger sample changes", "What happens to the interval with a bigger sample?"),
                ("transfer", "Why report both", "Why would someone report the interval and not just the p-value?"),
            ],
            "comprehension": [["interval", "range"], ["null value", "hypothesized value", "outside", "inside", "contains"], ["reject", "two-sided", "α", "alpha", "95"]],
            "application": ["interval", "contains", "outside", "(", "to", "between"],
            "reasoning": {"right": ["narrower", "smaller", "tighter", "shorter"], "wrong": ["wider", "same", "bigger"]},
            "misconceptions": [
                {"key": "ci-95-chance", "label": "95% chance the true value is in this interval", "patterns": [r"95 ?% (chance|probability) (that )?the (true|real|population)"], "probe": "So once I've computed it, there's a 95% chance the true mean is inside?"},
            ],
        },
    ],
}

from pack_coding import CODING_PATTERNS  # noqa: E402

PACKS = [STATS_HYPOTHESIS, CODING_PATTERNS]


def pack_by_key(key: str):
    return next((p for p in PACKS if p["key"] == key), None)


def pack_concept(pack_key: str, concept_key: str):
    pack = pack_by_key(pack_key)
    if not pack:
        return None
    return next((c for c in pack["concepts"] if c["key"] == concept_key), None)
