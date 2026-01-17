from search_agent import GroundedAgent
import pandas as pd
import json

def run_massive_evaluation(count=500):
    print(f"--- Starting Massive Evaluation: {count} matches ---")
    agent = GroundedAgent()
    report = agent.evaluate_batch(count)
    
    # Save results to a CSV for detailed analysis if needed
    df_results = pd.DataFrame(report['details'])
    df_results.to_csv('evaluation_results_500.csv', index=False)
    
    print("\n" + "="*40)
    print("FINAL EVALUATION REPORT")
    print("="*40)
    print(f"Total Matches Analyzed: {len(report['details'])}")
    print(f"Overall Accuracy: {report['accuracy']:.2%}")
    print("="*40)
    print("\nTop 10 Predictions Preview:")
    print(df_results.head(10))
    
    # Simple Confusion Matrix Logic
    print("\nOutcome Distribution (Predicted vs Actual):")
    dist = df_results.groupby(['pred', 'actual']).size().unstack(fill_value=0)
    print(dist)
    
if __name__ == "__main__":
    run_massive_evaluation(50)
