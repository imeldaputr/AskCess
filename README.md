# AskCess

How it works in a nutshell.

Imagine an office with a locked room (here e.g. financial data). Then an employee wants to enter temporarily. The process looks like this:
1. The employee writes "I need an access to financial data until 31 Januayry for auditing purposes".
2. The translator (LLM) converts that sentence to a clean data: which room, which access, until when.
3. The security (policy engine) checks the policy: is it allowed? and who needs to approve.
4. The higher-ups (a person) clicks "approve" or "reject".
5. The workers (workflow engine + worker) give the key, and automatically take it again when the time runs out, while logs all events.

The translator tho can not decide the approval, because that task belongs to the security and the human.