# AI usage
ChatGPT generated the initial architecture, Python backend, browser interface and documentation from the supplied task and CSV headers. The candidate should review, run and modify the code before submission.

## Specific AI mistake and correction
The earlier AI proposal treated QR verification as an immediately available solution. Inspection of the outlet CSV header shows no QR credential or owner verification field. The implementation therefore does not pretend that a scanned or manually selected outlet code proves identity; GPS is explicitly labeled weak evidence and outlet-specific verification is a next step. This is an observed design correction, not a claim that the candidate personally discovered it. Add your own genuine testing observations before submission.

## Final upgrade and observed correction
ChatGPT also added the Today workflow, billing comparison, outlet-code prototype and HTTP tests. The initial AI-generated territory alias list omitted CBE, Mdu, Nellai and Tanjore. Comparing the actual Town values with BDM territories exposed these omissions; the aliases were added and an automated test now verifies that all 820 outlets are assigned across the 12 workspaces. The candidate should reproduce the test and describe their own observations honestly.
