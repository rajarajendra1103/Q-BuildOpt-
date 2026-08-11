import dimod  # type: ignore

_HEADER = "=" * 50

class DWaveSolver:
    """D-Wave Ocean SDK local BQM solver.

    Uses the open-source Ocean SDK (dwave.samplers.TabuSampler) for
    local BQM optimization.

    NO D-Wave Leap API.
    NO DWAVE_API_TOKEN.
    NO cloud connection.
    NO quantum hardware.
    """

    SOLVER_LABEL = "D-Wave Ocean SDK Local"

    def __init__(self, use_hybrid: bool = False, num_reads: int = 100):
        self.use_hybrid = use_hybrid   # kept for interface compatibility; not used locally
        self.num_reads = num_reads
        self.sampler_name: str = self.SOLVER_LABEL

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def solve(self, bqm: dimod.BinaryQuadraticModel) -> dimod.SampleSet:
        """Solve the BQM locally using the D-Wave Ocean SDK TabuSampler.

        The BQM is passed through unmodified from the existing QUBO builder.
        Returns a dimod.SampleSet compatible with all existing downstream code.
        """
        print(_HEADER)
        print("D-WAVE OCEAN SDK LOCAL SOLVER")
        print(_HEADER)

        # Verify dwave-samplers is importable
        try:
            from dwave.samplers import TabuSampler  # type: ignore
        except ImportError:
            print()
            print("ERROR: D-Wave Ocean SDK local solver is not installed.")
            print()
            print("Install the required open-source Ocean package:")
            print("  pip install dwave-samplers>=1.0.0")
            print(_HEADER)
            raise SystemExit(1)

        num_vars = len(bqm.variables)
        num_interactions = len(bqm.quadratic)

        print()
        print(f"Solver:              {self.SOLVER_LABEL}")
        print(f"Execution:           Local")
        print(f"Quantum Hardware:    NO")
        print(f"Cloud API:           NO")
        print(f"Problem variables:   {num_vars}")
        print(f"Problem interactions:{num_interactions}")
        print(f"Reads requested:     {self.num_reads}")
        print()
        print(f"Running D-Wave Ocean SDK TabuSampler ({self.num_reads} reads)...")

        sampler = TabuSampler()
        sampleset = sampler.sample(bqm, num_reads=self.num_reads)

        print(f"Ocean SDK Local completed. Received {len(sampleset)} samples.")
        print(_HEADER)
        return sampleset
