from odoo_env.modules.deployments.infrastructure.texts import STEPS


class ConsoleProgress:
    def step(self, code: str) -> None:
        print(f"- {STEPS[code]}", flush=True)
