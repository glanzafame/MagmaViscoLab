"""Sample management for MagmaViscoLab."""

from data_io.data_reader import load_data
from core.sample import Sample


class SampleManager:

    def __init__(self):
        self.data = None
        self.samples = []

    def load_data(self, filename):
        data = load_data(filename)

        samples = [
            Sample.from_dict(row.to_dict())
            for _, row in data.iterrows()
        ]

        self.data = data
        self.samples = samples

        return self.samples

    def load_excel(self, filename):
        return self.load_data(filename)

    def get_sample(self, name):
        return next(
            (sample for sample in self.samples
             if sample.name == name),
            None
        )