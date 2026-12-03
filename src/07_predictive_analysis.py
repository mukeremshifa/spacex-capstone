# %% [markdown]
# # 7 · Predictive analysis: will the first stage land?
#
# Four classifiers are tuned with `GridSearchCV` (10-fold cross-validation) on standardised features and scored on a
# held-out test set: **logistic regression, support vector machine, decision tree, k-nearest neighbours**.
#
# Because the test set has only 18 launches, one wrong prediction moves accuracy by 5.6 points. So the notebook also
# runs a **repeated stratified cross-validation** of each tuned model on all 90 launches, to tell whether the models
# genuinely differ.

# %%
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns
from sklearn import preprocessing
from sklearn.model_selection import train_test_split, GridSearchCV, RepeatedStratifiedKFold, cross_val_score
from sklearn.linear_model import LogisticRegression
from sklearn.svm import SVC
from sklearn.tree import DecisionTreeClassifier
from sklearn.neighbors import KNeighborsClassifier
from sklearn.metrics import confusion_matrix, accuracy_score, f1_score, classification_report
from sklearn.pipeline import make_pipeline

sns.set_theme(style="whitegrid", context="talk")
IMG = "../images/"
data = pd.read_csv("../data/dataset_part_2.csv")
X = pd.read_csv("../data/dataset_part_3.csv")
Y = data["Class"].to_numpy()
print(X.shape, Y.shape, f"positive rate {Y.mean():.2f}")

# %% [markdown]
# ## 7.1 Standardise and split (80 / 20, `random_state=2`)

# %%
X_std = preprocessing.StandardScaler().fit(X).transform(X)
X_train, X_test, Y_train, Y_test = train_test_split(X_std, Y, test_size=0.2, random_state=2)
print("train", X_train.shape, "test", X_test.shape)

# %% [markdown]
# ## 7.2 Tune each model with GridSearchCV (cv = 10)

# %%
models = {
    "Logistic Regression": (LogisticRegression(max_iter=1000),
                            {"C": [0.01, 0.1, 1], "solver": ["lbfgs"]}),
    "SVM": (SVC(),
            {"kernel": ["linear", "rbf", "poly", "sigmoid"], "C": np.logspace(-3, 3, 5), "gamma": np.logspace(-3, 3, 5)}),
    "Decision Tree": (DecisionTreeClassifier(random_state=12),
                      {"criterion": ["gini", "entropy"], "splitter": ["best", "random"],
                       "max_depth": [2 * n for n in range(1, 10)], "max_features": ["sqrt"],
                       "min_samples_leaf": [1, 2, 4], "min_samples_split": [2, 5, 10]}),
    "KNN": (KNeighborsClassifier(),
            {"n_neighbors": list(range(1, 11)), "algorithm": ["auto", "ball_tree", "kd_tree", "brute"], "p": [1, 2]}),
}

fitted, rows = {}, []
for name, (estimator, grid) in models.items():
    search = GridSearchCV(estimator, grid, cv=10).fit(X_train, Y_train)
    fitted[name] = search
    y_hat = search.predict(X_test)
    rows.append({"model": name, "best_params": search.best_params_,
                 "cv_accuracy": search.best_score_, "test_accuracy": accuracy_score(Y_test, y_hat),
                 "test_f1": f1_score(Y_test, y_hat)})
    print(f"{name:20s} CV {search.best_score_:.3f} | test {rows[-1]['test_accuracy']:.3f} | {search.best_params_}")

results = pd.DataFrame(rows).set_index("model")
results[["cv_accuracy", "test_accuracy", "test_f1"]].round(3)

# %% [markdown]
# ## 7.3 Classification accuracy of all models

# %%
plot_df = results[["cv_accuracy", "test_accuracy"]].rename(
    columns={"cv_accuracy": "Cross-validation (train, 10-fold)", "test_accuracy": "Test set (18 launches)"})
ax = plot_df.plot(kind="bar", figsize=(13, 6), color=["#00798c", "#edae49"], width=0.75, rot=0)
for container in ax.containers:
    ax.bar_label(container, fmt="%.3f", fontsize=12, padding=2)
ax.set_ylim(0.5, 1.0); ax.set_ylabel("Accuracy"); ax.set_xlabel("")
ax.legend(loc="lower right", fontsize=12)
plt.tight_layout(); plt.savefig(IMG + "ml_accuracy.png", dpi=150, bbox_inches="tight"); plt.show()

# %% [markdown]
# ## 7.4 Robustness check: repeated stratified CV on all 90 launches (10 folds × 5 repeats)
# Each tuned model is refit inside every fold (scaler included, so nothing leaks from the held-out fold).

# %%
rskf = RepeatedStratifiedKFold(n_splits=10, n_repeats=5, random_state=42)
robust = {}
for name, search in fitted.items():
    pipe = make_pipeline(preprocessing.StandardScaler(), search.best_estimator_.__class__(**search.best_estimator_.get_params()))
    scores = cross_val_score(pipe, X.to_numpy(), Y, cv=rskf)
    robust[name] = scores
    print(f"{name:20s} {scores.mean():.3f} ± {scores.std():.3f}")
results["repeated_cv_mean"] = {k: v.mean() for k, v in robust.items()}
results["repeated_cv_std"] = {k: v.std() for k, v in robust.items()}

# %%
plt.figure(figsize=(13, 5))
sns.boxplot(data=pd.DataFrame(robust), palette=["#00798c", "#d1495b", "#edae49", "#6a4c93"])
plt.axhline(Y.mean(), ls="--", color="grey"); plt.text(3.45, Y.mean() + 0.01, "always 'lands'", ha="right", color="grey", fontsize=12)
plt.ylabel("Fold accuracy"); plt.title("Accuracy across 50 cross-validation folds")
plt.tight_layout(); plt.savefig(IMG + "ml_repeated_cv.png", dpi=150, bbox_inches="tight"); plt.show()

# %% [markdown]
# ## 7.5 Best model and its confusion matrix
# The best model is chosen by repeated-CV mean accuracy (the most data-efficient estimate); ties on the 18-launch test
# set are common, so test accuracy alone cannot separate the models.

# %%
best_name = results["repeated_cv_mean"].idxmax()
best = fitted[best_name]
y_hat = best.predict(X_test)
print("Best model:", best_name, best.best_params_)
print(classification_report(Y_test, y_hat, target_names=["did not land", "landed"]))

cm = confusion_matrix(Y_test, y_hat)
plt.figure(figsize=(7, 6))
sns.heatmap(cm, annot=True, fmt="d", cmap="Blues", cbar=False, annot_kws={"size": 22},
            xticklabels=["did not land", "landed"], yticklabels=["did not land", "landed"])
plt.xlabel("Predicted"); plt.ylabel("Actual"); plt.title(f"Confusion matrix · {best_name}")
plt.tight_layout(); plt.savefig(IMG + "ml_confusion_matrix.png", dpi=150, bbox_inches="tight"); plt.show()

# %% [markdown]
# ## 7.6 What does the model rely on? (decision-tree feature importance)

# %%
tree = fitted["Decision Tree"].best_estimator_
imp = pd.Series(tree.feature_importances_, index=X.columns).sort_values(ascending=False).head(10)
plt.figure(figsize=(11, 6))
sns.barplot(x=imp.values, y=imp.index, color="#00798c")
plt.xlabel("Importance"); plt.ylabel(""); plt.title("Top 10 features · decision tree")
plt.tight_layout(); plt.savefig(IMG + "ml_feature_importance.png", dpi=150, bbox_inches="tight"); plt.show()
imp.round(3)

# %%
results.round(3).to_csv("../data/model_results.csv")
results.round(3)
