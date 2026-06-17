from dataclasses import dataclass


@dataclass
class PrintJob:
    id: int
    model_file_path: str
    density: int
    project_id: int
    creation_date: str
    estimated_end_date: str
    plastic_id: int
    description: str
    issuer_id: int
    status_id: int
    is_hidden: bool = False,
    required_amount: int = 1
    ready_amount: int = 0
    used_plastic: float = 0
