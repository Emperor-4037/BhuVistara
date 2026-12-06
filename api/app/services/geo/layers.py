import json
from ...config import PROCESSED_ROOT
def layers():
    return {'items':json.loads((PROCESSED_ROOT/'c4'/'wms_layers.json').read_text(encoding='utf-8'))}
