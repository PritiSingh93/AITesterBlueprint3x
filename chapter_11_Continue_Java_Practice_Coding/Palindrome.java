public class Palindrome{
    public static void main(String[] args) {
    String s = "Playwright";
    String rev = "";
    for(int i=s.length()-1; i>=0; i--){
         rev = rev + s.charAt(i);
    }           
    if (s.equals(rev)){
        System.out.println("The string is a palindrome");
    }
    else{
        System.out.println("The string is not a palindrome");
    }

    }
}