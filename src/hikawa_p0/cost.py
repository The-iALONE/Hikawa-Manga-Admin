from dataclasses import dataclass


@dataclass(frozen=True)
class CostEstimate:
    approach: str
    input_tokens: int
    output_tokens: int
    input_usd_per_million: float
    output_usd_per_million: float

    def cost(self, segment_count: int) -> float:
        input_tokens = self.input_tokens * segment_count
        output_tokens = self.output_tokens * segment_count
        return (
            input_tokens * self.input_usd_per_million
            + output_tokens * self.output_usd_per_million
        ) / 1_000_000
