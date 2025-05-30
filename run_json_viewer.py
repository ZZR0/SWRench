#!/usr/bin/env python
# -*- coding: utf-8 -*-

"""
入口脚本，用于运行JSON Viewer应用
"""

from json_viewer.app import app

if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000) 