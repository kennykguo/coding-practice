`timescale 1ns/1ps
module lane_adders (
    input logic [15:0] a, b,
    output logic [17:0] y
);
    logic [8:0] a_low, b_low;
    logic [8:0] a_high, b_high;
    // These unsigned assignments add a zero at the high end.
    assign a_low = a[7:0];
    assign b_low = b[7:0];
    assign a_high = a[15:8];
    assign b_high = b[15:8];
    assign y[8:0] = a_low + b_low;
    assign y[17:9] = a_high + b_high;
endmodule
