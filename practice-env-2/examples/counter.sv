`timescale 1ns/1ps
module counter #(
    parameter LIMIT = 10
) (
    input logic clk, rst, en,
    output logic [3:0] count,
    output logic tick
);
    // LIMIT is 1..16. Four bits hold counts 0..15.
    // Reset is synchronous and active high.
    always_ff @(posedge clk) begin
        if (rst) begin
            count <= 4'd0;
            tick <= 1'b0;
        end else begin
            tick <= 1'b0;
            if (en) begin
                if (count == LIMIT - 1) begin
                    count <= 4'd0;
                    tick <= 1'b1;
                end else begin
                    count <= count + 4'd1;
                end
            end
        end
    end
endmodule
