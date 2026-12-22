# Go sender playground

From the monorepo root install the Python test dependencies from requirements.txt, then run `sdks/go/app/run`. Open the printed address (default http://127.0.0.1:8734). For parallel runs choose an available port using `PORT=0 sdks/go/app/run`.

The shared lab provides the user interface and isolated fixture server. Each API request goes through the compiled Go driver and the public SDK resource method. Use **Connect via OAuth** to try simulated browser approval, **Flows** for multi-step scenarios, and **Events** for signed synthetic payloads. **Run all checks** exercises the driver across the shared suite.

Use synthetic data only. Individual API examples start in a fresh fixture. Workflow steps share state. The app never needs your live API keys.
