import json

DEFECT_TYPE_TEXT_MAP = {
    'E.1': 'Documentation',
    'E.1.1': 'Textual Changes',
    'E.1.2': 'Language Features',
    'E.2': 'Visual Representation',
    'E.3': 'Structure',
    'E.3.1': 'Organization',
    'E.3.2': 'Solution Approach',
    'F.1': 'Interface',
    'F.2': 'Logic',
    'F.3': 'Resource',
    'F.4': 'Check',
    'F.5': 'Support',
    'F.6': 'Larger Defects',
}

def load_jsonl(path):
    with open(path, "r") as f:
        data = [json.loads(line) for line in f.readlines() if line.strip() != '']
    return data

def distribute_analysis():
    data = load_jsonl("/SWRBench/data/swr_datasets.jsonl")

    print(len(data))
    
    defect_type = {}
    defect_type_count = {}
    defect_count = {}
    for item in data:
        count = len(item['defects'])
        defect_count[count] = defect_count.get(count, 0) + 1
        type_count = len(set([defect['defect_type'] for defect in item['defects']]))
        defect_type_count[type_count] = defect_type_count.get(type_count, 0) + 1
        for defect in item['defects']:
            defect_type_text = f"{defect['defect_type']} {DEFECT_TYPE_TEXT_MAP[defect['defect_type']]}"
            if defect_type_text not in defect_type:
                defect_type[defect_type_text] = 0
            defect_type[defect_type_text] += 1

    print(defect_type)
    print(defect_count)
    print(defect_type_count)

def analyze_pr_data():
    data = load_jsonl("/SWRBench/data/swr_datasets.jsonl")

    for item in data:
        print(item['pr_id'])
        print(item['pr_title'])
        print(item['pr_description'])

if __name__ == "__main__":
    distribute_analysis()