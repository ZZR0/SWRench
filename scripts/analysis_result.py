import os
import json
import csv
import argparse
from pathlib import Path
import sys

def get_nested_value(data_dict, key_string):
    """
    Retrieves a value from a nested dictionary using a slash-separated key string.
    Example: get_nested_value(data, 'overall_classification/accuracy')
    """
    keys = key_string.split('/')
    value = data_dict
    current_path = []
    try:
        for key in keys:
            current_path.append(key)
            if isinstance(value, dict):
                value = value[key]
            elif isinstance(value, list):
                try:
                    # Try converting key to integer for list index access
                    index = int(key)
                    value = value[index]
                except (ValueError, IndexError):
                    print(f"Warning: Could not access index '{key}' in list for metric path '{key_string}'")
                    return None
            else:
                # Handle cases where a part of the path is not a dictionary or list
                print(f"Warning: Expected dict or list at key '{key}' but found {type(value)} for metric path '{key_string}'")
                return None
        return value
    except (KeyError, TypeError, IndexError) as e:
        full_path = '/'.join(current_path)
        print(f"Warning: Could not retrieve metric '{key_string}'. Error accessing '{full_path}': {e}")
        return None # Metric not found or path is invalid

def main():
    parser = argparse.ArgumentParser(
        description="Extract evaluation results from analysis_results in evaluation.json files and save to CSV.",
        formatter_class=argparse.RawTextHelpFormatter # Keep formatting in help messages
    )
    parser.add_argument(
        '--logs_dir',
        type=str,
        default='/SWRBench/logs',
        help='Root directory containing experiment logs (default: /SWRBench/logs).'
    )
    parser.add_argument(
        '--experiments',
        nargs='+',
        help='List of experiment subdirectories (relative to logs_dir) to process.\n'
             'Example: Base-Review/deepseek-chat "Model-X/Some Variant"'
    )
    parser.add_argument(
        '--metrics',
        nargs='+',
        help='List of metrics to extract from the "analysis_results" section.\n'
             'Use slash notation (/) for nested keys.\n'
             'Example: overall_classification/accuracy defects_all/hit_rate defects_by_type/F.2/precision'
    )
    parser.add_argument(
        '--output',
        type=str,
        default='/SWRBench/logs/results/summary.csv',
        help='Path to the output CSV file (e.g., results/summary.csv).'
    )

    args = parser.parse_args()
    args.experiments = [
        'Base-Review/deepseek-chat', 'Base-Review/deepseek-reasoner', 'Base-Review/gemini-2.0-flash-exp', 'Base-Review/gemini-2.0-flash-thinking-exp', 'Base-Review/gemini-2.5-pro-exp-03-25',
        
        'CR-Agent/deepseek-chat', 'CR-Agent/deepseek-reasoner', 'CR-Agent/gemini-2.0-flash-exp', 'CR-Agent/gemini-2.0-flash-thinking-exp', 'CR-Agent/gemini-2.5-pro-exp-03-25',
        
        'PR-Agent/deepseek-chat', 'PR-Agent/deepseek-reasoner', 'PR-Agent/gemini-2.0-flash-exp', 'PR-Agent/gemini-2.0-flash-thinking-exp', 'PR-Agent/gemini-2.5-pro-exp-03-25',
        'PR-Agent/gemini-2.5-pro-exp-03-25-0414', 'PR-Agent/gemini-2.5-pro-exp-03-25-0415', 'PR-Agent/gemini-2.5-pro-exp-03-25-041501', 'PR-Agent/gemini-2.5-pro-exp-03-25-041502',
        'PR-Agent/gemini-2.5-pro-exp-03-25-041503tmp10', 
        
        'SWR-Agent/deepseek-chat', 'SWR-Agent/gemini-2.0-flash-exp', 'SWR-Agent/gemini-2.5-pro-exp-03-25',
        
        'NPR-Review/gemini-2.5-pro-exp-03-25-0415', 'NPR-Review/gemini-2.5-pro-exp-03-25-041501', 'NPR-Review/gemini-2.5-pro-exp-03-25-041502', 
        'NPR-Review/gemini-2.5-pro-exp-03-25-0415commitnodesc', 'NPR-Review/gemini-2.5-pro-exp-03-25-0415cutdiffnodesc', 
        'NPR-Review/gemini-2.5-pro-exp-03-25-0415desc', 'NPR-Review/gemini-2.5-pro-exp-03-25-0415mdout', 'NPR-Review/gemini-2.5-pro-exp-03-25-0415ori',
    ]
    args.metrics = [
        'submit', 'valid', 'error', 
        'overall_classification/precision', 'overall_classification/recall', 'overall_classification/f1',
        'defects_all/precision', 'defects_all/recall', 'defects_all/f1',
        'defects_by_type/E.1.1/precision', 'defects_by_type/E.1.1/recall', 'defects_by_type/E.1.1/f1',
        'defects_by_type/E.1.2/precision', 'defects_by_type/E.1.2/recall', 'defects_by_type/E.1.2/f1',
        'defects_by_type/E.2/precision', 'defects_by_type/E.2/recall', 'defects_by_type/E.2/f1',
        'defects_by_type/E.3.1/precision', 'defects_by_type/E.3.1/recall', 'defects_by_type/E.3.1/f1',
        'defects_by_type/E.3.2/precision', 'defects_by_type/E.3.2/recall', 'defects_by_type/E.3.2/f1',
        'defects_by_type/F.1/precision', 'defects_by_type/F.1/recall', 'defects_by_type/F.1/f1',
        'defects_by_type/F.2/precision', 'defects_by_type/F.2/recall', 'defects_by_type/F.2/f1',
        'defects_by_type/F.3/precision', 'defects_by_type/F.3/recall', 'defects_by_type/F.3/f1',
        'defects_by_type/F.4/precision', 'defects_by_type/F.4/recall', 'defects_by_type/F.4/f1',
        'defects_by_type/F.5/precision', 'defects_by_type/F.5/recall', 'defects_by_type/F.5/f1',
        'defects_by_type/F.6/precision', 'defects_by_type/F.6/recall', 'defects_by_type/F.6/f1',
    ]
    args.output = '/SWRBench/logs/results/summary.csv'
    
    results_data = []
    # Use the user-provided metric keys directly for lookup within 'analysis_results' and for the header
    metric_keys = args.metrics

    logs_root_path = Path(args.logs_dir)

    print(f"Using logs directory: {logs_root_path}")
    print(f"Processing experiments: {args.experiments}")
    print(f"Extracting metrics: {args.metrics}")
    print(f"Outputting to: {args.output}")

    for experiment_rel_path in args.experiments:
        # Use the relative path as the experiment identifier
        experiment_id = experiment_rel_path
        eval_file_path = logs_root_path / experiment_rel_path / 'evaluation.json'

        print(f"Processing Experiment: '{experiment_id}'")
        print(f"Checking file: {eval_file_path}")

        if not eval_file_path.is_file():
            print(f"  Warning: Evaluation file not found, skipping.")
            continue

        try:
            with open(eval_file_path, 'r', encoding='utf-8') as f:
                data = json.load(f)
            print(f"  Successfully read and parsed JSON.")
        except json.JSONDecodeError as e:
            print(f"  Warning: Error decoding JSON, skipping. Error: {e}")
            continue
        except Exception as e:
             print(f"  Warning: Error reading file, skipping: {e}")
             continue

        # Get the 'analysis_results' dictionary
        analysis_base = data.get('analysis_results')
        if analysis_base is None:
            print(f"  Warning: 'analysis_results' key not found in the JSON data, skipping.")
            continue
        if not isinstance(analysis_base, dict):
             print(f"  Warning: 'analysis_results' key contains unexpected data type ({type(analysis_base)}), skipping.")
             continue

        # Extract metrics for this experiment
        experiment_metrics = {'Experiment': experiment_id}
        print(f"  Extracting metrics...")
        metrics_found_count = 0
        for metric_key in metric_keys:
             # Lookup the metric within the analysis_base dictionary
             value = get_nested_value(analysis_base, metric_key)
             if value is not None:
                 experiment_metrics[metric_key] = value
                 metrics_found_count += 1
                 # print(f"    Found {metric_key}: {value}") # Optional: verbose logging
             else:
                 experiment_metrics[metric_key] = 'N/A' # Use 'N/A' for missing metrics
                 print(f"    Metric '{metric_key}' not found or error during retrieval.")

        if metrics_found_count > 0:
            results_data.append(experiment_metrics)
            print(f"  Extracted {metrics_found_count}/{len(metric_keys)} metrics for this experiment.")
        else:
            print(f"  Warning: No requested metrics found for experiment '{experiment_id}'.")


    if not results_data:
        print("No results could be extracted based on the provided experiments and metrics.")
        print("Please check:")
        print("  - If the --experiments paths are correct relative to --logs_dir.")
        print("  - If evaluation.json exists in those directories.")
        print("  - If the --metrics names are correct and exist within the 'analysis_results' section of the JSON files.")
        sys.exit(1) # Exit if no data to write

    # Prepare for CSV writing
    header = ['Experiment'] + metric_keys
    output_path = Path(args.output)

    # Create parent directory if it doesn't exist
    try:
        output_path.parent.mkdir(parents=True, exist_ok=True)
        print(f"Ensured output directory exists: {output_path.parent}")
    except Exception as e:
        print(f"Error creating output directory {output_path.parent}: {e}")
        sys.exit(1)


    try:
        with open(output_path, 'w', newline='', encoding='utf-8') as csvfile:
            # Use extrasaction='ignore' in case some rows lack certain metric keys unexpectedly
            # Although we add 'N/A', this adds robustness.
            writer = csv.DictWriter(csvfile, fieldnames=header, extrasaction='ignore')
            writer.writeheader()
            writer.writerows(results_data)
        print(f"Results successfully saved to {output_path}")
    except IOError as e:
        print(f"Error writing CSV file to {output_path}: {e}")
        sys.exit(1)
    except Exception as e:
        print(f"An unexpected error occurred during CSV writing: {e}")
        sys.exit(1)

if __name__ == "__main__":
    main()
