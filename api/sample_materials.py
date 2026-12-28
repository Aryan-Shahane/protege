"""Sample lecture notes for trying the app without your own files.

Written for this project: a short intro-statistics unit on hypothesis
testing. Pages are separated so source citations show page numbers.
"""

SAMPLE_TITLE = "Sample · Lecture 14 notes, hypothesis testing.txt"

SAMPLE_PAGES = [
    """Lecture 14: Hypothesis testing
Sampling distributions
A sampling distribution is the distribution of a statistic, such as the sample mean, over all possible samples of the same size n from a population.
It is not the distribution of the data in one sample. It describes how the statistic would vary if we repeated the study again and again.
As n grows, the sampling distribution of the sample mean gets narrower and more concentrated around the population mean.""",
    """Standard error
The standard error (SE) is the standard deviation of a statistic's sampling distribution.
For the sample mean, SE = s / sqrt(n). Quadrupling the sample size halves the standard error.
Do not confuse the standard error with the standard deviation of the data: the SD describes individuals, the SE describes the statistic.""",
    """Null and alternative hypotheses
The null hypothesis H0 is the claim of no effect or no difference. We assume it is true and look for evidence against it.
The alternative hypothesis Ha is what we conclude if the data are surprising under H0. It can be one-sided (greater than or less than) or two-sided (not equal).
Failing to reject H0 does not prove H0 is true. It means the data did not give strong enough evidence against it.""",
    """Test statistics
A test statistic measures how far the sample result is from the null value, in units of standard error: z = (estimate - null value) / SE.
With the same observed difference, a larger sample gives a smaller SE and therefore a larger test statistic.""",
    """p-values
The p-value is the probability, assuming H0 is true, of a result at least as extreme as the one observed.
A small p-value means data like ours would be unusual if the null hypothesis were true.
The p-value is not the probability that H0 is true. With the same effect size, a larger sample gives a smaller p-value.""",
    """Significance level
The significance level alpha (α) is a cutoff chosen before collecting data, often 0.05.
We reject H0 when p ≤ α. Otherwise we fail to reject H0.
Alpha is also the Type I error rate we are willing to accept. Using α = 0.01 makes it harder to reject H0.""",
    """Type I and Type II errors
A Type I error rejects a true null hypothesis (a false positive). Its probability is α.
A Type II error fails to reject a false null hypothesis (a false negative). Its probability is β.
Lowering α reduces Type I errors but increases Type II errors when nothing else changes.""",
    """Power
Power is the probability that the test rejects H0 when a real effect exists. Power = 1 - β.
Power increases with a larger sample size, a larger true effect, and a larger α.
Power is not 1 - α. Plan the sample size before the study so power is high enough, often 0.8.""",
    """Confidence intervals and tests
A two-sided test at level α rejects H0 exactly when the null value falls outside the (1 - α) confidence interval.
A 95% confidence interval comes from a method that captures the true value in 95% of repeated samples. It is not a 95% chance that this particular interval contains the true mean.
Larger samples give narrower confidence intervals.""",
]
