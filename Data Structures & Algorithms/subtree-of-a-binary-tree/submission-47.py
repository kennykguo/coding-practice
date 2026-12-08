# Definition for a binary tree node.
# class TreeNode:
#     def __init__(self, val=0, left=None, right=None):
#         self.val = val
#         self.left = left
#         self.right = right

class Solution:   
    def isSubtree(self, root: Optional[TreeNode], subRoot: Optional[TreeNode]) -> bool:
        
        


        def is_same_tree(tree1, tree2):
            if tree1 and tree2 and tree1.val == tree2.val:
                return is_same_tree(tree1.left, tree2.left) and is_same_tree(tree1.right, tree2.right)
            if not tree1 and not tree2:
                return True
            if not tree1 and tree2:
                return False
            if tree1 and not tree2:
                return False
            return False

        if not root:
            return False
        
        # traverse all trees
        if is_same_tree(root, subRoot):
            return True
        
        # need to continue traversing
        return self.isSubtree(root.left, subRoot) or self.isSubtree(root.right, subRoot)