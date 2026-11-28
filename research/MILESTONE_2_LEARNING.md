# Milestone 2 learning notes

These notes explain the implemented work. Numerical findings come from saved development predictions and are exploratory; they are not final test results.

## Turning a formula into numbers

For GaAs, half the atoms are Ga and half are As. An elemental-fraction representation puts 0.5 in each of those two columns and zero in the other 116 columns. Ga2As2 gives the same vector. The vocabulary always includes elements 1–118, so a new composition has the same number and ordering of columns. A column for an element absent from training cannot teach the model that element's effects.

Magpie adds chemical context. It looks up fixed elemental properties such as electronegativity, covalent radius, valence-electron counts and periodic-table position, then calculates statistics over the constituent elements. A weighted mean electronegativity uses atomic fractions as weights; a range measures the difference between the largest and smallest values. These are summaries of elements, not a calculation of the compound's bonding or crystal structure.

The installed preset has 22 properties ×6 statistics =132 features. Its six elemental ground-state band-gap statistics are cached/documented but excluded from baseline inputs as a conservative target-adjacent information safeguard. This gives 126 Magpie-safe features. Combined with 118 fractions, there are 244 features. The preset has no separate stoichiometric-norm block. All 4,604 rows featurised without missing values; synthetic tests still check missing-data behaviour.

Fractions identify which elements occur. Chemical descriptors can relate different elements through shared properties. This could help transfer to unfamiliar chemistry, but averaging loses local bonding and phase information. Combining both representations may add useful information or redundant dimensions. The result must be measured, not assumed.

## What each baseline learns

The median dummy predicts the training median for every material. Here both training medians are zero because reported zero labels are common. Its perfect zero-subset MAE says nothing about positive-gap prediction.

Ridge fits a weighted sum of features. It penalises large coefficients to limit overfitting, controlled by alpha. It can extrapolate beyond training targets. In our random split, training-standardisation amplified a nearly constant magnetic-moment descriptor and Ridge extrapolated extremely badly. A simple model is not automatically a stable one.

A random forest averages many decision trees. Each tree asks successive threshold questions about the descriptors, using random subsets of training rows and optionally features. Averaging reduces sensitivity to individual trees. Predictions tend towards averages of training labels in leaves, so large gaps can be underpredicted.

Gradient boosting adds trees sequentially to correct the current model's errors. XGBoost is an efficient implementation. We fixed 200 trees and a small learning rate, comparing depths three and six on development data. This is a conventional baseline, not a new algorithm.

Nearest neighbours finds training rows close to the query in standardised feature space, then averages their labels with distance weights. We compared five and fifteen neighbours. This is different from the planned strict analogue rule: a near descriptor vector need not differ by a single same-group substitution or share a structure.

## Why the partitions and preprocessing matter

Training fits the model and every learned preprocessing quantity. Development selects hyperparameters and supports exploratory comparisons. Calibration is reserved for future uncertainty calibration. Test is reserved for a final frozen comparison. Using test outcomes repeatedly would turn the test into another development set.

An imputer learns each feature's median from training, and a scaler learns its training mean and standard deviation. They then apply those fixed quantities to development. Learning them from all records would let withheld distributions influence the model. Upstream `impute_nan=False` means Matminer itself does not fill elemental gaps using its table-wide averages; our imputer is a separate, training-only operation.

Equivalent compositions must stay together because the same input appearing in train and evaluation would exaggerate generalisation. Chemical-system grouping is stronger: every composition with the same element set stays together. Nevertheless, random composition splitting already leaves many systems unseen when most systems contain one record. In our random development split, 413 of 586 unique compositions have unseen systems. Neither development set contains an entirely unseen element.

The original five folds overlap in training and development roles. Pooling all their development results could influence later evaluation on another fold's tests. We therefore retain a common fold-0 chemical-system test/calibration lockbox and create two development workflows only inside its remaining pool. The dataset was previously inspected descriptively; we claim computational separation, not researcher blinding.

## Reading the actual errors

MAE is the average size of an error in eV. R² compares squared errors with predicting the evaluation population's mean: 1 is perfect, 0 matches that mean baseline, and negative values can be arbitrarily poor. R² is undefined for a subgroup with identical targets, such as all zero labels. RMSE puts extra emphasis on large errors. Mean signed error indicates systematic overprediction (positive) or underprediction (negative).

XGBoost/Magpie-safe had the lowest development MAE among the tested combinations in both workflows: 0.503 eV for random-composition development and 0.490 eV for system-grouped development. Their R² values are about 0.635 and 0.595. These are different populations, so the slightly lower grouped MAE does not establish that unfamiliar chemistry is easier or refute a controlled shift hypothesis.

For the same model, zero/positive-gap MAE is 0.365/0.645 eV in random development and 0.392/0.606 eV in grouped development. Primary-window MAE is 0.409/0.433 eV respectively. Positive gaps are systematically underpredicted on average. A good-looking aggregate number can conceal these weaknesses. Residual plots show the tendency to overpredict near zero and underpredict larger gaps.

Composition-balanced metrics give each distinct composition equal total weight, preventing repeated equivalent formulas receiving extra influence. They are close to record metrics here because only three groups repeat. Excluding all conflicting groups and refitting gives XGBoost/Magpie-safe MAE 0.509/0.487 eV (random/grouped). This sensitivity changes training and evaluation together; it does not resolve the physical cause of conflicting measurements.

## What I should be able to explain independently

A defensible interview explanation is: “I am investigating whether composition and established chemical descriptors can support reliable prediction of reported experimental band gaps. I preserved the original data, grouped equivalent compositions, protected final evaluation labels, and compared five conventional models with small predetermined searches. Chemical descriptors helped the stronger nonlinear baselines on development data, but positive-gap errors and a severe Ridge extrapolation failure showed why aggregate accuracy is insufficient. Next I would test strict training analogues and uncertainty under controlled chemistry shifts after independent protocol review.”

The work establishes a reproducible development baseline and specific failure modes. It does not establish final generalisation accuracy, calibrated uncertainty, causal substitution trends, a new ML method, new-material discovery or application qualification. The promising analogue-pair statistics and availability justify testing analogue methods later; they do not already demonstrate a benefit.
