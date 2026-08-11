import dimod  # type: ignore

class SimulatedAnnealingSolver:
    """Classical BQM solver using SimulatedAnnealingSampler."""

    def __init__(self, num_reads: int = 100):
        self.num_reads = num_reads
        try:
            from dwave.samplers import SimulatedAnnealingSampler  # type: ignore
            self.sampler = SimulatedAnnealingSampler()
        except ImportError:
            try:
                from neal import SimulatedAnnealingSampler  # type: ignore
                self.sampler = SimulatedAnnealingSampler()
            except ImportError:
                raise ImportError("Neither 'dwave-samplers' nor 'neal' is installed.")

    def solve(self, bqm: dimod.BinaryQuadraticModel) -> dimod.SampleSet:
        """Sample BQM using Simulated Annealing."""
        print(f"Running Classical Simulated Annealing ({self.num_reads} reads)...")
        sampleset = self.sampler.sample(bqm, num_reads=self.num_reads)
        print(f"Simulated Annealing completed. Received {len(sampleset)} samples.")
        return sampleset
