from __future__ import annotations

import os
import sys

sys.path.insert(0, os.path.dirname(__file__))
from ubuntu_ssh import run

cmd = r"""
cd /opt/rubberbazar/backend
node <<'NODE'
require('dotenv').config();
const { config } = require('./dist/config');
console.log('merchant', config.zibal.merchant);
console.log('callback', config.zibal.callbackUrl);
console.log('frontend', config.frontendUrl);
console.log('sandbox', String(config.zibal.merchant).toLowerCase() === 'zibal');
NODE
# Also confirm latest API boot has no sandbox warning
tail -n 5 /opt/rubberbazar/backend/logs/api-out.log
"""
code, out, err = run(cmd, timeout=60)
sys.stdout.write(out)
if err.strip():
    sys.stderr.write(err)
raise SystemExit(code)
