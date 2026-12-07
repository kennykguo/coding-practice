`timescale 1ns/1ps
// Packed-vector selection
// Original problem: https://hdlbits.01xz.net/wiki/Mux256to1v
// Read ../README.md for the contract and checks.
module top_module (
    input logic [1023:0] in,
    input logic [7:0] sel,
    output logic [3:0] out
);
    // TODO: implement the circuit. Outputs are intentionally undriven.
endmodule
