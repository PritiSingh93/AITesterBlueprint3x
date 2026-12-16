public class ReverseStringStringBuilder{
    public static void main(String[] args) {
        String s = "Playwright";
        StringBuilder rev = new StringBuilder();
        for(int i=s.length()-1; i>=0; i--){
            char c =s.charAt(i);
            rev.append(c);
        }
        System.out.println(rev); // Code to reverse the string
    }
}
