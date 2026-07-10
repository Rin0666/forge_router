"""Track 1 agent modules package.

Pipeline stages:
- intake: load tasks from disk
- routing: classify tasks and choose a provider/model
- execution: call local or online models
- reporting: write results and usage summaries
"""
