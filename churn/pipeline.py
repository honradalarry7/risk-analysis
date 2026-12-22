"""Run the whole pipeline: generate data -> train models -> batch score."""
from .generate_data import generate
from .score import score
from .train import train

if __name__ == "__main__":
    print("customers generated: %d" % generate())
    report = train()
    for m in report["models"]:
        print("%-20s auc=%.4f precision=%.4f recall=%.4f" % (m["name"], m["roc_auc"], m["precision"], m["recall"]))
    print("best model: %s" % report["best"])
    print("risk bands: %s" % score())
