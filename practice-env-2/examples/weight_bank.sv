`timescale 1ns/1ps
module weight_bank (
    input logic clk, rst, load, swap,
    input logic signed [7:0] weight_in,
    output logic signed [7:0] active, shadow,
    output logic signed [7:0] selected
);
    // Bypass for a datapath that needs shadow on the swap edge.
    always_comb begin
        if (swap) begin
            selected = shadow;
        end else begin
            selected = active;
        end
    end
    always_ff @(posedge clk) begin
        if (rst) begin
            active <= 8'd0;
            shadow <= 8'd0;
        end else begin
            if (load) begin
                shadow <= weight_in;
            end
            if (swap) begin
                active <= shadow;
            end
        end
    end
endmodule
