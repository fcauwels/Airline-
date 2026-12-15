class Station:
    def __init__(self, name: str, stage: int):
        self.name: str = name
        self.stage: int = stage

    def __repr__(self) -> str:
        return f"Station(stage={self.stage},name={self.name})"
