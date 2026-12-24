"""Run: python main.py [file.csv]. Without a file, uses the synthetic sample."""
import json
import sys

import analysis
import crew
from make_data import make_data


def main():
    if len(sys.argv) > 1:
        df = analysis.load(sys.argv[1])
    else:
        df, truth = make_data()
        found = set(analysis.anomalies(df))
        real = set(truth["outlier_ids"])
        print(f"Injected outliers found: {len(found & real)}/{len(real)}; false alarms: {len(found - real)}")
    print(json.dumps(analysis.all_metrics(df), indent=2))
    summary, source = crew.run(df)
    print(f"\nSummary [{source}]:\n{summary}")


if __name__ == "__main__":
    main()
