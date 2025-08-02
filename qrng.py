from qiskit import QuantumCircuit, Aer, execute

def generate_quantum_random():
    """Generate a random number using a quantum circuit."""
    qc = QuantumCircuit(8, 8)  # 8 qubits for an 8-bit number
    qc.h(range(8))  # Apply Hadamard gates to create superposition
    qc.measure(range(8), range(8))
    simulator = Aer.get_backend('qasm_simulator')
    job = execute(qc, simulator, shots=1)
    result = job.result()
    counts = result.get_counts(qc)
    return int(list(counts.keys())[0], 2)  # Convert binary string to integer

if __name__ == "__main__":
    random_number = generate_quantum_random()
    print(f"Generated quantum random number: {random_number}")
